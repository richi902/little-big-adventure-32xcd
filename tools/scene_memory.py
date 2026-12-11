#!/usr/bin/env python3
"""Independent scene packs and conservative regional resource-lifetime models.

Packs contain caller-supplied bytes and must stay in ignored build/ when built
from originals. Reports contain metadata only. Sizes and CPU placement supplied
in a profile remain modeling assumptions, never hardware workload measurements.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

MAGIC = b"LBA0BPK\0"
HEADER = struct.Struct("<8sII32s")
LIMITS = {"sh2_sdram": 192 * 1024, "sub_program_ram": 384 * 1024,
          "word_ram": 192 * 1024, "main_ram": 48 * 1024}


def _size(value, label):
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError(f"{label}: expected nonnegative integer")
    return value


def _ids(values, label):
    if not isinstance(values, list) or any(not isinstance(x, str) or not x for x in values):
        raise ValueError(f"{label}: expected nonempty string IDs")
    if len(set(values)) != len(values):
        raise ValueError(f"{label}: duplicate IDs")
    return values


def dependency_closure(resources, roots):
    """Return sorted transitive IDs; cycles are finite and missing IDs fail."""
    pending = list(_ids(roots, "roots"))
    found = set()
    while pending:
        ident = pending.pop()
        if ident in found:
            continue
        if ident not in resources:
            raise ValueError(f"missing dependency: {ident}")
        if not isinstance(resources[ident], dict):
            raise ValueError(f"invalid dependency record: {ident}")
        found.add(ident)
        pending.extend(_ids(resources[ident].get("dependencies", []), f"{ident} dependencies"))
    return sorted(found)


def build_pack(resources, dependencies, roots):
    """Build deterministic, deduplicated, self-contained transitive scene pack."""
    if not isinstance(resources, dict) or not isinstance(dependencies, dict):
        raise ValueError("resources and dependencies must be mappings")
    if any(not isinstance(k, str) or not k or not isinstance(v, bytes)
           for k, v in resources.items()):
        raise ValueError("resources must map string IDs to bytes")
    records = {k: {"dependencies": dependencies.get(k, [])} for k in resources}
    selected = dependency_closure(records, roots)
    payload = bytearray()
    entries = []
    by_digest = {}
    for ident in selected:
        data = resources[ident]
        digest = hashlib.sha256(data).hexdigest()
        # Compare bytes too; a hash identity is not authorization to alias unequal data.
        previous = by_digest.get(digest)
        if previous is not None and previous[1] == data:
            offset = previous[0]
        else:
            payload.extend(b"\0" * (-len(payload) % 4))
            offset = len(payload)
            payload.extend(data)
            by_digest[digest] = (offset, data)
        entries.append({"id": ident, "offset": offset, "bytes": len(data),
                        "sha256": digest, "dependencies": records[ident]["dependencies"]})
    directory = json.dumps({"version": 1, "roots": sorted(roots), "entries": entries},
                           sort_keys=True, separators=(",", ":")).encode("utf-8")
    return HEADER.pack(MAGIC, len(directory), len(payload), hashlib.sha256(directory).digest()) + directory + payload


def read_pack(data):
    """Validate complete pack directory, extents, aliases, dependencies and hashes."""
    if not isinstance(data, bytes) or len(data) < HEADER.size:
        raise ValueError("truncated pack header")
    magic, directory_size, payload_size, digest = HEADER.unpack_from(data)
    if magic != MAGIC or HEADER.size + directory_size + payload_size != len(data):
        raise ValueError("invalid pack magic or total bounds")
    directory = data[HEADER.size:HEADER.size + directory_size]
    if hashlib.sha256(directory).digest() != digest:
        raise ValueError("directory hash mismatch")
    try:
        metadata = json.loads(directory)
    except (ValueError, UnicodeError) as error:
        raise ValueError("invalid directory JSON") from error
    if not isinstance(metadata, dict) or type(metadata.get("version")) is not int or metadata["version"] != 1:
        raise ValueError("unsupported directory version")
    roots = _ids(metadata.get("roots"), "roots")
    entries = metadata.get("entries")
    if not isinstance(entries, list):
        raise ValueError("invalid entries")
    payload = data[HEADER.size + directory_size:]
    result, records, extents = {}, {}, []
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("invalid entry")
        ident = entry.get("id")
        if not isinstance(ident, str) or not ident or ident in result:
            raise ValueError("invalid or duplicate resource ID")
        offset = _size(entry.get("offset"), "offset")
        size = _size(entry.get("bytes"), "bytes")
        if offset % 4 or offset > len(payload) or size > len(payload) - offset:
            raise ValueError("invalid resource extent")
        block = payload[offset:offset + size]
        digest = hashlib.sha256(block).hexdigest()
        if digest != entry.get("sha256"):
            raise ValueError("resource hash mismatch")
        for start, end, previous_hash in extents:
            if size and end > offset and start < offset + size:
                if (start, end, previous_hash) != (offset, offset + size, digest):
                    raise ValueError("overlapping nonidentical resource extents")
        extents.append((offset, offset + size, digest))
        result[ident] = block
        records[ident] = {"dependencies": _ids(entry.get("dependencies"), "dependencies")}
    if set(dependency_closure(records, roots)) != set(result):
        raise ValueError("pack contains unreachable resources")
    covered = 0
    for start, end, _ in sorted(set(extents)):
        if start > covered:
            if start - covered > 3 or any(payload[covered:start]):
                raise ValueError("unreferenced payload bytes")
        covered = max(covered, end)
    if covered != len(payload):
        raise ValueError("unreferenced trailing payload")
    return result


def simulate(inventory, profile):
    """Model whole-scene eviction and serial chunked ingress/decompression.

    Resources: id, category, decoded_bytes, stored_bytes, dependencies (optional).
    Scenes: id, resources (roots). Missing/null sizes and unmapped categories fail
    closed. Per-region null values retain known lower bounds and explicit reasons.
    Profile persistent allocations are baseline code/stacks/state etc. Scratch
    applies during decoding; render scratch belongs in persistent allocations.
    No cross-scene resource caches survive. Direct ROM IDs require explicit
    profile selection and consume no RAM here (ROM budgeting is a separate tool).
    The profile must establish a suitable cartridge-reading consumer; this
    generic size model cannot prove CPU bus visibility or source-layout support.
    """
    if not isinstance(inventory, dict) or not isinstance(profile, dict):
        raise ValueError("inventory and profile must be mappings")
    limits = dict(LIMITS)
    external = profile.get("external_cartridge_ram")
    if external is not None:
        if not isinstance(external, dict) or external.get("kind") != "simulation_only":
            raise ValueError("external RAM must be an explicit simulation_only profile")
        capacity = _size(external.get("writable_bytes"), "external RAM capacity")
        if capacity not in (0, 512*1024, 1024*1024, 2*1024*1024, 4*1024*1024, 7*1024*1024):
            raise ValueError("unsupported simulated external RAM capacity")
        boot = _size(external.get("boot_storage_bytes"), "boot storage")
        backing = _size(external.get("total_cartridge_backing_bytes"), "cartridge backing")
        if not boot or boot + capacity > backing or boot > 4*1024*1024:
            raise ValueError("boot storage and writable data exceed cartridge backing")
        if capacity == 7*1024*1024 and (boot > 1024*1024 or backing > 8*1024*1024):
            raise ValueError("7 MiB simulation permits at most 1 MiB separate boot storage")
        limits["external_cartridge_ram"] = capacity
    for region, value in profile.get("limits_bytes", {}).items():
        if region not in limits:
            raise ValueError(f"unknown region: {region}")
        value = _size(value, "limit")
        if region == "external_cartridge_ram" and value > external["writable_bytes"]:
            raise ValueError("external RAM limit exceeds declared writable capacity")
        limits[region] = value
    rows = inventory.get("resources", [])
    if not isinstance(rows, list):
        raise ValueError("resources must be a list")
    resources = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("invalid resource record")
        ident = row.get("id")
        if not isinstance(ident, str) or not ident or ident in resources:
            raise ValueError("invalid or duplicate resource ID")
        resources[ident] = row
    scenes = inventory.get("scenes", [])
    if not isinstance(scenes, list) or any(not isinstance(s, dict) for s in scenes):
        raise ValueError("invalid scene records")
    scene_ids = [s.get("id") for s in scenes]
    def valid_scene_id(value):
        return (isinstance(value, str) and bool(value)) or (type(value) is int and value >= 0)
    if any(not valid_scene_id(x) for x in scene_ids) or len(set(scene_ids)) != len(scene_ids):
        raise ValueError("invalid or duplicate scene ID")
    chunk = _size(profile.get("transfer_chunk_bytes", 8192), "chunk")
    if chunk == 0:
        raise ValueError("transfer chunk must be positive")
    history = _size(profile.get("decoder_history_bytes", 4096), "history")
    input_region = profile.get("input_region", "sub_program_ram")
    decode_region = profile.get("decode_region", "sub_program_ram")
    transfer_regions = profile.get("transfer_regions", ["word_ram", "main_ram"])
    _ids(transfer_regions, "transfer_regions")
    direct = set(_ids(profile.get("direct_rom_ids", []), "direct_rom_ids"))
    if direct - resources.keys():
        raise ValueError("direct ROM ID missing from inventory")
    def direct_sizes(ids):
        unique = {}
        for ident in ids:
            row = resources[ident]
            size = _size(row.get("decoded_bytes"), f"direct ROM resource {ident} decoded_bytes")
            unique[(str(row.get("sha256") or ident), size)] = size
        return unique
    direct_unique = direct_sizes(direct)
    direct_bytes = sum(direct_unique.values())
    if external is not None and direct_bytes > external["boot_storage_bytes"]:
        raise ValueError("direct ROM resources exceed separate boot storage")
    mappings = profile.get("category_regions", {})
    scratch = profile.get("scratch", {})
    caches = profile.get("bounded_caches", {})
    if not isinstance(caches, dict):
        raise ValueError("bounded_caches must be a category mapping")
    for category, cache in caches.items():
        if not isinstance(category, str) or not category or not isinstance(cache, dict):
            raise ValueError("invalid bounded cache definition")
        if cache.get("region") not in limits:
            raise ValueError(f"unknown bounded cache region: {cache.get('region')}")
        if _size(cache.get("bytes"), "cache bytes") == 0:
            raise ValueError("bounded cache must have positive capacity")
        if type(cache.get("streaming", False)) is not bool:
            raise ValueError("bounded cache streaming must be boolean")
    for region in [input_region, decode_region, *transfer_regions, *mappings.values(), *scratch]:
        if region not in limits:
            raise ValueError(f"unknown region: {region}")
    if profile.get("default_region") is not None and profile["default_region"] not in limits:
        raise ValueError("invalid default region")
    for value in scratch.values():
        _size(value, "scratch")
    live = {r: {} for r in limits}
    totals = {r: 0 for r in limits}
    trace = []
    active_scene = None
    peaks = dict(totals)

    def allocate(region, name, size, lifetime):
        size = _size(size, name)
        if name in live[region]:
            raise ValueError(f"allocation already live: {name}")
        live[region][name] = (size, lifetime)
        totals[region] += size
        peaks[region] = max(peaks[region], totals[region])
        trace.append({"event": "allocate", "scene": active_scene, "region": region,
                      "name": name, "bytes": size, "lifetime": lifetime,
                      "total_bytes": totals[region]})

    def free(region, name):
        size, lifetime = live[region].pop(name)
        totals[region] -= size
        trace.append({"event": "free", "scene": active_scene, "region": region,
                      "name": name, "bytes": size, "lifetime": lifetime,
                      "total_bytes": totals[region]})

    baseline_unknown = {r: [] for r in limits}
    for region, allocations in profile.get("persistent", {}).items():
        if region not in limits:
            raise ValueError(f"unknown region: {region}")
        if not isinstance(allocations, list):
            raise ValueError("persistent region allocations must be a list")
        for allocation in allocations:
            if not isinstance(allocation, dict) or not isinstance(allocation.get("name"), str) or not allocation["name"]:
                raise ValueError("persistent allocation needs a nonempty name")
            name = allocation["name"]
            if allocation.get("bytes") is None:
                baseline_unknown[region].append(f"persistent allocation {name} has unknown size")
            else:
                allocate(region, "persistent:" + name, allocation["bytes"], "persistent")
    baseline = dict(totals)
    results = []

    def evict():
        for region in limits:
            for name, (_, lifetime) in list(live[region].items()):
                if lifetime != "persistent":
                    free(region, name)
        trace.append({"event": "scene_evicted", "scene": active_scene, "totals_bytes": dict(totals)})
        if totals != baseline:
            raise AssertionError("scene eviction retained resources")

    for scene in scenes:
        evict()
        active_scene = scene["id"]
        trace.append({"event": "scene_begin", "scene": active_scene, "totals_bytes": dict(totals)})
        peaks = dict(totals)
        unknown = {r: list(v) for r, v in baseline_unknown.items()}
        selected = dependency_closure(resources, scene.get("resources", []))
        scene_direct = direct.intersection(selected)
        cache_report = {}
        # A cache is a capacity experiment, not an observed access trace. Each
        # category shares one allocation; decoded assets are fetched serially
        # into it and cannot all be assumed simultaneously resident.
        for category, cache in caches.items():
            members = [i for i in selected if i not in direct and resources[i].get("category") == category]
            if not members:
                continue
            region, capacity = cache["region"], cache["bytes"]
            unique_sizes = {}
            unknown_source, oversized = [], []
            for ident in members:
                row = resources[ident]
                decoded = row.get("decoded_bytes")
                if decoded is None:
                    unknown_source.append(ident)
                    continue
                decoded = _size(decoded, "decoded_bytes")
                key = (str(row.get("sha256") or ident), decoded)
                unique_sizes[key] = decoded
                if decoded > capacity:
                    oversized.append(ident)
            source_bytes = sum(unique_sizes.values())
            cache_bytes = min(source_bytes, capacity)
            allocate(region, "cache:" + category, cache_bytes, "scene")
            if unknown_source:
                unknown[region].append(f"{category}: cache source size unknown")
            if oversized and not cache.get("streaming", False):
                unknown[region].append(f"{category}: resource exceeds whole-resource cache capacity; consumer compatibility unknown")
            cache_report[category] = {
                "region": region, "capacity_bytes": capacity, "cache_bytes": cache_bytes,
                "source_bytes": None if unknown_source else source_bytes,
                "known_source_bytes": source_bytes, "resource_count": len(members),
                "unique_resource_count": len(unique_sizes), "resources_too_large": oversized,
                "streaming": cache.get("streaming", False),
                "status": "bounded_memory_only",
                "limitation": "Cache miss rate, reachable concurrent consumers and performance are unmeasured; streaming requires a compatible consumer."}
        for ident in selected:
            row = resources[ident]
            if ident in direct:
                trace.append({"event": "direct_rom", "scene": active_scene, "resource": ident})
                continue
            category = row.get("category")
            cache = caches.get(category)
            destination = cache["region"] if cache else mappings.get(category, profile.get("default_region"))
            if destination is None:
                for region in limits:
                    unknown[region].append(f"{ident}: unmapped category {row.get('category')}")
                continue
            decoded, stored = row.get("decoded_bytes"), row.get("stored_bytes")
            if decoded is not None:
                _size(decoded, "decoded_bytes")
                if cache:
                    trace.append({"event": "cache_fill", "scene": active_scene,
                                  "resource": ident, "category": category,
                                  "region": destination, "source_bytes": decoded,
                                  "streaming": cache.get("streaming", False)})
                else:
                    allocate(destination, "resource:" + ident, decoded, "scene")
            else:
                unknown[destination].append(f"{ident}: decoded size unknown")
            # The input is consumed in chunks. Full decoded destination allocation
            # stays live while decoder history and all transfer buffers overlap.
            if stored is None:
                unknown[input_region].append(f"{ident}: stored size unknown")
                input_bytes = 0
            else:
                input_bytes = min(_size(stored, "stored_bytes"), chunk)
            if decoded is None:
                for region in set(transfer_regions + [decode_region]):
                    unknown[region].append(f"{ident}: transfer output size unknown")
                output_bytes = 0
            else:
                output_bytes = min(decoded, chunk)
                if cache and cache.get("streaming", False):
                    output_bytes = min(output_bytes, cache["bytes"])
            temporary = []

            def transient(region, name, size):
                allocate(region, name, size, "load")
                temporary.append((region, name))

            transient(input_region, "input:" + ident, input_bytes)
            # codec can be 'raw'; unknown codec conservatively retains history.
            if row.get("codec") != "raw":
                transient(decode_region, "history:" + ident, history)
            if destination != decode_region:
                transient(decode_region, "decode_output:" + ident, output_bytes)
            for region in transfer_regions:
                if region != destination:
                    transient(region, "transfer:" + ident, output_bytes)
            for region, size in scratch.items():
                transient(region, "scratch:" + ident, size)
            for region, name in reversed(temporary):
                free(region, name)
        regional = {}
        for region, limit in limits.items():
            reasons = sorted(set(unknown[region]))
            fits = False if peaks[region] > limit else (None if reasons else True)
            regional[region] = {"limit_bytes": limit,
                                "steady_bytes": None if reasons else totals[region],
                                "peak_bytes": None if reasons else peaks[region],
                                "known_steady_bytes": totals[region],
                                "known_peak_bytes": peaks[region], "fits": fits,
                                "unknowns": reasons}
        results.append({"id": active_scene, "resource_ids": selected,
                        "direct_rom_resource_count": len(scene_direct),
                        "direct_rom_unique_resource_count": len(direct_sizes(scene_direct)),
                        "direct_rom_bytes": sum(direct_sizes(scene_direct).values()),
                        "bounded_caches": cache_report,
                        "regions": regional,
                        "status": "over_budget" if any(x["fits"] is False for x in regional.values())
                        else "unknown" if any(x["fits"] is None for x in regional.values())
                        else "within_modeled_limits"})
    evict()
    ranking = {region: [{"id": scene["id"],
                         "peak_bytes": scene["regions"][region]["peak_bytes"],
                         "known_peak_bytes": scene["regions"][region]["known_peak_bytes"]}
                        for scene in sorted(results, key=lambda s: (-s["regions"][region]["known_peak_bytes"], str(s["id"])))]
               for region in limits}
    return {"schema_version": 1, "model": "serial chunked load; complete scene eviction",
            "evidence": "size-driven simulation; profile allocations and execution schedule are assumptions",
            "limitations": ["No hardware time/bandwidth measurement", "No proof of semantic dependency completeness",
                            "Unknown peaks rank by known lower bound only", "No implicit target codec or format conversion",
                            "Bounded caches establish capacity only; concurrent consumers, misses and performance require workload traces",
                            "Direct ROM IDs assume an explicitly suitable cartridge-reading consumer; CPU bus visibility and source-layout support remain unverified"],
            "baseline_known_bytes": baseline, "scenes": results, "ranking": ranking,
            "direct_rom_resource_count": len(direct), "direct_rom_bytes": direct_bytes,
            "direct_rom_unique_resource_count": len(direct_unique),
            "trace": trace,
            "status": "over_budget" if any(s["status"] == "over_budget" for s in results)
            else "unknown" if not results or any(s["status"] == "unknown" for s in results)
            else "within_modeled_limits"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = simulate(json.loads(args.inventory.read_text()), json.loads(args.profile.read_text()))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    except (ValueError, KeyError, OSError, TypeError) as error:
        parser.exit(1, f"scene memory simulation failed: {error}\n")
    print(f"{len(result['scenes'])} scenes: {result['status']}; {args.output}")


if __name__ == "__main__":
    main()

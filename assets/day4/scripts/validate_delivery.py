#!/usr/bin/env python3
"""ThrowShroom Day 4 delivery validator.

Independent completeness gate. Never fabricates a pass: every check inspects
files on disk and cross-checks manifest claims against machine-readable audit
evidence. Anything not proven is reported UNVERIFIED, not PASS.

Usage:
    python assets/day4/scripts/validate_delivery.py            # full run, writes validation_inventory.json
    python assets/day4/scripts/validate_delivery.py --self-test # negative self-tests (must reject bad data)
Exit code: 0 if no FAIL findings, 1 otherwise.
"""
import glob
import hashlib
import json
import os
import sys
import tempfile

DAY4 = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.normpath(os.path.join(DAY4, "..", ".."))

REQUIRED_SPECIES = 30
REQUIRED_APPEARANCES = 60
REQUIRED_ACTIONS = {"Idle", "Walk", "Hop", "Happy", "Hit",
                    "BriarTransformation", "CollectionCelebration"}
ENV_EXPECTED = {"trees": 8, "bushes": 8, "flowers": 12, "mushrooms": 6,
                "rocks": 5, "fences": 4, "platforms": 4, "bridges": 5,
                "arches": 6, "signs": 6, "gardens": 3, "houses": 3, "tiles": 6}
# map worker normalizes the 6 ground/tile slabs under the name "terrain"
CATEGORY_ALIASES = {"tiles": ("tiles", "terrain")}
ENV_TOTAL = 76
ANIMAL_CEILINGS = {"small": 2000, "medium": 3500, "large": 5000, "legendary": 6000}
# Delivery size classes from the user ceilings. Optional explicit per-species
# overrides: animals/manifest.json["sizeClassOverrides"][species] = small|medium|large.
# This explicit classifier is still advisory until the optimizer confirms class
# assignments; failures against these ceilings are never suppressed.
DEFAULT_LARGE_SPECIES = {
    "Deer", "Capybara", "Koala", "Peacock", "Axolotl", "ArcticFox",
    "SnowLeopard", "MiniDragon", "SpiritDeer",
}
FOLIAGE_BUDGET = 700
FBX_MAGIC = b"Kaydara FBX Binary"
VARIANTS = ("Wild", "Briar")
SHAPES = {"Block", "Ball", "Cylinder"}


def _path(maybe, *bases):
    """Resolve a manifest path against several candidate roots, any separator."""
    for base in bases:
        for norm in (maybe.replace("\\", os.sep), maybe.replace("/", os.sep)):
            p = os.path.normpath(os.path.join(base, norm))
            if os.path.exists(p):
                return p
    return None


def _md5(p):
    with open(p, "rb") as fh:
        return hashlib.md5(fh.read()).hexdigest()


def _vec3(v):
    return isinstance(v, list) and len(v) == 3 and all(isinstance(x, (int, float)) for x in v)


def check_recipe(parts, findings, fid):
    """Validate AnimalParts.json schema. parts: parsed dict or None."""
    if parts is None:
        findings.append((fid, "FAIL", "AnimalParts.json missing or invalid JSON"))
        return
    species = sorted(parts)
    findings.append((fid, "INFO", f"{len(species)} species in recipe"))
    errors = []
    for s in species:
        variants = parts[s]
        if not isinstance(variants, dict):
            errors.append(f"{s}: variants not an object")
            continue
        missing = [v for v in VARIANTS if v not in variants]
        if missing:
            errors.append(f"{s}: missing variant(s) {missing}")
        for v, pl in variants.items():
            if v not in VARIANTS:
                errors.append(f"{s}: unexpected variant {v}")
            if not isinstance(pl, list) or not pl:
                errors.append(f"{s}/{v}: part list empty or not a list")
                continue
            names = {p.get("name") for p in pl if isinstance(p, dict)}
            if "Body" not in names:
                errors.append(f"{s}/{v}: no 'Body' part (rig contract requires Body bone tag)")
            for p in pl:
                nm = p.get("name", "?")
                if not _vec3(p.get("size")) or any(x <= 0 for x in p.get("size", [1, 1, 1]) if isinstance(x, (int, float))):
                    errors.append(f"{s}/{v}/{nm}: size not 3 positive numbers: {p.get('size')}")
                for key in ("position", "rotation"):
                    if not _vec3(p.get(key)):
                        errors.append(f"{s}/{v}/{nm}: {key} not a 3-number vector: {p.get(key)}")
                if not _vec3(p.get("color")) or not all(0 <= x <= 1 for x in p.get("color", [0, 0, 0]) if isinstance(x, (int, float))):
                    errors.append(f"{s}/{v}/{nm}: color not 3 floats in [0,1]: {p.get('color')}")
                if p.get("shape") not in SHAPES:
                    errors.append(f"{s}/{v}/{nm}: shape {p.get('shape')!r} not in {sorted(SHAPES)}")
    for e in errors:
        findings.append((fid, "FAIL", e))
    if not errors:
        findings.append((fid, "PASS", "all species/variants present, geometry/colors/shapes schema-valid, Body contract met"))


def check_species_completeness(parts, manifest, findings):
    """30 species x 2 variants, consistent across recipe, manifest and audit sources."""
    recipe_keys = {f"{s}_{v}" for s, vs in (parts or {}).items() for v in vs if v in VARIANTS}
    man_keys = set()
    if manifest:
        for a in manifest.get("appearances", []):
            if isinstance(a.get("species"), str) and isinstance(a.get("variant"), str):
                man_keys.add(f"{a['species']}_{a['variant']}")
        sp = {a["species"] for a in manifest.get("appearances", [])}
        if len(sp) != REQUIRED_SPECIES:
            findings.append(("species_completeness", "FAIL",
                             f"manifest has {len(sp)} species, required {REQUIRED_SPECIES}"))
        if manifest.get("speciesCount") != len(sp):
            findings.append(("species_completeness", "FAIL",
                             f"manifest speciesCount={manifest.get('speciesCount')} != actual {len(sp)}"))
        if manifest.get("appearanceCount") != len(man_keys):
            findings.append(("species_completeness", "FAIL",
                             f"manifest appearanceCount={manifest.get('appearanceCount')} != actual {len(man_keys)}"))
    else:
        findings.append(("species_completeness", "FAIL", "animals manifest missing"))
    for label, keys in (("recipe", recipe_keys), ("manifest", man_keys)):
        if len(keys) != REQUIRED_APPEARANCES:
            findings.append(("species_completeness", "FAIL",
                             f"{label}: {len(keys)} appearances, required {REQUIRED_APPEARANCES}"))
    for label, keys in (("manifest", man_keys), ("recipe", recipe_keys)):
        gap = keys - man_keys if label == "recipe" else keys - recipe_keys
        if gap:
            findings.append(("species_completeness", "FAIL", f"{label} vs other source mismatch: {sorted(gap)[:8]}"))
    if len(recipe_keys) == REQUIRED_APPEARANCES and len(man_keys) == REQUIRED_APPEARANCES and recipe_keys == man_keys:
        findings.append(("species_completeness", "PASS",
                         f"{REQUIRED_SPECIES} species x {len(VARIANTS)} variants consistent across recipe and manifest"))


def check_rig_evidence(audit, manifest, findings):
    """Rig status per appearance must be proven by rig-audit.json, not file existence."""
    if audit is None:
        findings.append(("rig_evidence", "FAIL",
                         "animals/rig-audit.json missing: rig completion UNPROVEN; manifest 'integrated' claims unverifiable"))
        return
    entries = {e.get("file"): e for e in audit if isinstance(e, dict)}
    by_app = {}
    if manifest:
        for a in manifest.get("appearances", []):
            by_app[f"{a['species']}_{a['variant']}"] = a
    missing = sorted(set(by_app) - set(entries))
    if missing:
        findings.append(("rig_evidence", "FAIL",
                         f"no rig-audit entry for {len(missing)} appearance(s), e.g. {missing[:6]}"))
    ok_count = 0
    for key in sorted(entries):
        e = entries[key]
        need = {"armatures": 1, "actions": len(REQUIRED_ACTIONS)}
        shape_ok = (e.get("armatures") == need["armatures"]
                    and e.get("actions") == need["actions"]
                    and isinstance(e.get("weightedMeshes"), int) and e.get("weightedMeshes") > 0
                    and e.get("weightedMeshes") == e.get("meshes"))
        names_ok = REQUIRED_ACTIONS.issubset(set(e.get("actionNames") or []))
        if not shape_ok or not names_ok:
            findings.append(("rig_evidence", "FAIL",
                             f"{key}: audit invalid armatures={e.get('armatures')} actions={e.get('actions')} "
                             f"weighted={e.get('weightedMeshes')}/{e.get('meshes')} actionNamesOk={names_ok}"))
            continue
        ok_count += 1
        if e.get("rerigged") is not True:
            findings.append(("rig_evidence", "UNVERIFIED",
                             f"{key}: rerigged=False (pre-existing armature accepted on counts only; "
                             f"preArmatures={e.get('preArmatures')})"))
        app = by_app.get(key)
        if app is not None and app.get("rig") == "integrated":
            for f in ("armatures", "actions", "bones", "weightedMeshes", "meshes"):
                if f in e and app.get(f) != e.get(f):
                    findings.append(("rig_evidence", "FAIL",
                                     f"{key}: manifest {f}={app.get(f)} != audit {e.get(f)}"))
    total_ap = len(by_app)
    if ok_count == REQUIRED_APPEARANCES and not missing:
        findings.append(("rig_evidence", "PASS",
                         f"{ok_count}/{REQUIRED_APPEARANCES} appearances: 1 armature, 7 named actions, "
                         f"all meshes rigid-weighted, manifest agrees"))
    else:
        findings.append(("rig_evidence", "FAIL",
                         f"only {ok_count}/{total_ap or REQUIRED_APPEARANCES} appearances fully proven by audit"))
    findings.append(("rig_evidence", "UNVERIFIED",
                     "rig-audit is Blender-side data. Studio import/animation playback of the 60 real animal "
                     "FBXs NOT tested. Do not claim 'final rig successful in Roblox' from this file alone."))


def check_fbx(pattern_dirs, label, findings, min_size=1000):
    files = sorted(glob.glob(os.path.join(pattern_dirs, "*.fbx")))
    if not files:
        findings.append((label, "FAIL", f"no FBX files under {pattern_dirs}"))
        return files
    bad = []
    for f in files:
        if os.path.getsize(f) < min_size:
            bad.append(os.path.basename(f) + " <1KB")
            continue
        with open(f, "rb") as fh:
            if not fh.read(len(FBX_MAGIC)) == FBX_MAGIC:
                bad.append(os.path.basename(f) + " bad binary-FBX header")
    if bad:
        findings.append((label, "FAIL", f"{len(bad)} invalid FBX: {bad[:8]}"))
    else:
        findings.append((label, "PASS", f"{len(files)} FBX files nonempty with valid binary header"))
    return files


def check_template_animations(day4, findings):
    files = check_fbx(os.path.join(day4, "animations", "qa", "**"), "template_anim_fbx", findings)
    if len(files) != 28:
        findings.append(("template_anim_fbx", "FAIL",
                         f"expected 28 template animation FBX (4 families x 7 actions), found {len(files)}"))
    ri_path = os.path.join(day4, "qa", "qa_reimport.json")
    if not os.path.exists(ri_path):
        findings.append(("template_reimport", "FAIL", "qa/qa_reimport.json missing"))
        return
    ri = json.load(open(ri_path, encoding="utf-8"))
    fl = ri.get("files", [])
    notok = [os.path.basename(x["file"]) for x in fl if not (x.get("ok") and x.get("motion"))]
    if len(fl) != 28:
        findings.append(("template_reimport", "FAIL", f"reimport covers {len(fl)} files, expected 28"))
    if notok:
        findings.append(("template_reimport", "FAIL", f"reimport not-ok: {notok[:8]}"))
    if len(fl) == 28 and not notok:
        findings.append(("template_reimport", "PASS",
                         "28/28 template FBX reimported with nonempty armature + motion fcurves"))
    findings.append(("template_reimport", "UNVERIFIED",
                     "Roundtrip proof covers the 4 rig TEMPLATE files only. The 60 exported real-animal "
                     "FBXs have NOT been reimported/Studio-tested."))


def check_environment(day4, findings):
    mp = os.path.join(day4, "map", "asset_manifest.json")
    if not os.path.exists(mp):
        findings.append(("environment", "FAIL", "map/asset_manifest.json missing"))
        return
    mm = json.load(open(mp, encoding="utf-8"))
    from collections import Counter
    cats = Counter(a.get("category") for a in mm)
    if len(mm) != ENV_TOTAL:
        findings.append(("environment", "FAIL", f"{len(mm)} env entries, required {ENV_TOTAL}"))
    for cat, want in sorted(ENV_EXPECTED.items()):
        names = CATEGORY_ALIASES.get(cat, (cat,))
        got = sum(cats.get(n, 0) for n in names)
        if got != want:
            findings.append(("environment", "FAIL", f"category {cat!r} (aliases {names}): manifest has {got}, spec requires {want}"))
    for cat in sorted(set(cats) - {n for names in CATEGORY_ALIASES.values() for n in names} - (set(ENV_EXPECTED) - set(CATEGORY_ALIASES))):
        findings.append(("environment", "FAIL", f"category {cat!r} x{cats[cat]} not in delivery spec"))
    missb = [a["blend"] for a in mm if not _path(a.get("blend", ""), day4.replace(os.sep, "/"), DAY4, ROOT)]
    missf = [a["fbx"] for a in mm if not _path(a.get("fbx", ""), ROOT, DAY4)]
    if missb:
        findings.append(("environment", "FAIL", f"{len(missb)} env .blend paths unresolvable: {missb[:5]}"))
    if missf:
        findings.append(("environment", "FAIL", f"{len(missf)} env .fbx paths unresolvable: {missf[:5]}"))
    bad_geom = []
    for a in mm:
        szb = a.get("size_blender")
        b = a.get("bounds_blender")
        if not _vec3(szb) or any(x <= 0 for x in szb):
            bad_geom.append(a.get("name", "?") + " size")
        if not (isinstance(b, list) and len(b) == 2 and all(_vec3(v) for v in b)) \
           or (isinstance(b, list) and len(b) == 2 and any(b[0][i] >= b[1][i] for i in range(3))):
            bad_geom.append(a.get("name", "?") + " bounds")
    if bad_geom:
        findings.append(("environment", "FAIL", f"invalid geometry metadata: {bad_geom[:8]}"))
    findings.append(("environment", "INFO", "triangle summary: " + ", ".join(
        f"{a.get('name')}={a.get('triangles')}" for a in sorted(mm, key=lambda a: -a.get("triangles", 0))[:3])))
    over_fol = [f"{a.get('name')}={a.get('triangles')}" for a in mm
                if a.get("category") in ("flowers", "bushes") and a.get("triangles", 0) > FOLIAGE_BUDGET]
    findings.append(("budget", "PENDING",
                     "foliage optimization in progress; re-audit evidence required after asset updates."))
    for item in over_fol:
        findings.append(("budget", "FAIL",
                         f"small-foliage ceiling exceeded: {item} tri > {FOLIAGE_BUDGET}"))


def check_rojo_primitive_distinction(day4, findings):
    dv = os.path.join(day4, "map", "delivery_verification.json")
    if not os.path.exists(dv):
        findings.append(("rojo_world", "UNVERIFIED", "map/delivery_verification.json missing; primitive-vs-mesh distinction unproven"))
        return
    data = json.load(open(dv, encoding="utf-8"))
    rw = data.get("rojo_world", {})
    if rw.get("mesh_part_count") != 0:
        findings.append(("rojo_world", "FAIL", f"rojo_world.mesh_part_count={rw.get('mesh_part_count')}, expected 0 (stand-in world)"))
    else:
        findings.append(("rojo_world", "PASS",
                         "Rojo world confirmed: 0 MeshParts, primitive Part stand-ins; "
                         "no Blender meshes/MeshIds imported into the live World"))
    if rw.get("compatibility_copy_identical") is not True:
        findings.append(("rojo_world", "FAIL", "compatibility_copy_identical is not true"))
    else:
        findings.append(("rojo_world", "PASS", "root World.model.json compatibility copy byte-identical"))


def check_world_model(root, day4, findings):
    files = {
        "root World.model.json (compat)": os.path.join(root, "World.model.json"),
        "day4 World.model.json": os.path.join(day4, "World.model.json"),
    }
    for label, p in files.items():
        if not os.path.exists(p):
            findings.append(("world_model", "FAIL", f"{label} missing"))
            continue
        try:
            w = json.load(open(p, encoding="utf-8"))
            n = len(w.get("$children", []))
            findings.append(("world_model", "INFO", f"{label}: valid JSON, {n} top-level folders, {os.path.getsize(p)} bytes"))
        except Exception as exc:
            findings.append(("world_model", "FAIL", f"{label}: invalid JSON ({exc})"))
    root_key = "root World.model.json (compat)"
    day4_key = "day4 World.model.json"
    if os.path.exists(files[root_key]) and os.path.exists(files[day4_key]):
        same = _md5(files[root_key]) == _md5(files[day4_key])
        findings.append(("world_model", "INFO", f"root and day4 copies identical: {same}"))


def check_animal_assets(day4, manifest, findings):
    ap = manifest.get("appearances", []) if manifest else []
    miss = []
    for a in ap:
        for key in ("blend", "fbx", "preview"):
            v = a.get(key)
            if not v or not _path(v, DAY4, os.path.join(day4, "exports"), os.path.join(day4, "previews"),
                                   os.path.join(day4, "animals"), ROOT):
                miss.append(f"{a.get('species')}_{a.get('variant')}.{key}")
    if miss:
        findings.append(("animal_assets", "FAIL", f"{len(miss)} unresolvable asset paths: {miss[:8]}"))
    else:
        findings.append(("animal_assets", "PASS",
                         f"all blend/fbx/preview paths for {len(ap)} appearances resolve on disk"))
    sheets = [os.path.join(day4, "previews", "animals", n) for n in ("contact-sheet.png", "common-contact-sheet.png")]
    for s in sheets:
        if os.path.exists(s) and os.path.getsize(s) > 1000:
            findings.append(("animal_assets", "PASS", f"showcase {os.path.basename(s)} present ({os.path.getsize(s)} bytes)"))
        else:
            findings.append(("animal_assets", "FAIL", f"showcase {os.path.basename(s)} missing/too small"))
    rars = {}
    for a in ap:
        rars[a.get("rarity")] = rars.get(a.get("rarity"), 0) + 1
    findings.append(("animal_assets", "INFO", f"rarity distribution: {rars}"))
    findings.append(("budget", "PENDING",
                     "animal optimization in progress; current geometry exceeds explicit user ceilings. "
                     "Delivery is NOT complete even after a rerun until every appearance passes."))
    overrides = (manifest or {}).get("sizeClassOverrides", {})
    if not isinstance(overrides, dict):
        findings.append(("budget", "FAIL", "sizeClassOverrides must be an object keyed by species"))
        overrides = {}
    bad_override = sorted(set(overrides.values()) - set(ANIMAL_CEILINGS))
    if bad_override:
        findings.append(("budget", "FAIL", f"invalid sizeClassOverrides values: {bad_override}"))
    counts = {k: 0 for k in ANIMAL_CEILINGS}
    over = []
    for a in ap:
        species = a.get("species", "?")
        rarity = a.get("rarity")
        if rarity == "Legendary":
            cls = "legendary"
        elif species in overrides:
            cls = overrides[species]
        else:
            cls = "large" if species in DEFAULT_LARGE_SPECIES else "small"
        if cls not in counts:
            findings.append(("budget", "FAIL", f"{species}: invalid size class {cls!r}"))
            continue
        counts[cls] += 1
        tri = a.get("triangles")
        if not isinstance(tri, int):
            over.append(f"{species}_{a.get('variant')} invalid triangles={tri!r}")
        elif tri > ANIMAL_CEILINGS[cls]:
            over.append(f"{species}_{a.get('variant')}={tri}>{ANIMAL_CEILINGS[cls]}({cls})")
    for violation in over:
        findings.append(("budget", "FAIL", f"animal ceiling exceeded: {violation}"))
    findings.append(("budget", "INFO",
                     f"animal ceilings tri: {ANIMAL_CEILINGS}; classified appearances: {counts}; "
                     f"current over-ceiling appearances: {len(over)}"))
    sep = [f"{a['species']}_{a['variant']}.{k}" for a in ap for k in ("blend", "fbx", "preview")
           if isinstance(a.get(k), str) and "\\" in a[k] or (isinstance(a.get(k), str) and not a[k].startswith("assets/day4"))]
    if sep:
        findings.append(("animal_assets", "MINOR",
                         f"{len(sep)} manifest paths use inconsistent separator/root; all still resolve"))


def check_backups(root, day4, findings):
    bdir = os.path.join(day4, "backups", "gameplay")
    runs = sorted(os.listdir(bdir)) if os.path.isdir(bdir) else []
    if not runs:
        findings.append(("source_backup", "FAIL", "no timestamped gameplay backup found"))
        return
    latest = os.path.join(bdir, runs[-1])
    drift, gone, clean = [], [], []
    for f in sorted(os.listdir(latest)):
        cur = os.path.join(root, f)
        if not os.path.exists(cur):
            gone.append(f)
        elif _md5(cur) != _md5(os.path.join(latest, f)):
            drift.append(f)
        else:
            clean.append(f)
    findings.append(("source_backup", "INFO", f"latest backup {runs[-1]}: {len(clean)} identical, "
                     f"{len(drift)} diverged from root, {len(gone)} absent from root"))
    if drift:
        findings.append(("source_backup", "UNVERIFIED",
                         f"backup predates current root code ({len(drift)} files diverged: {drift}); "
                         f"backup is a rollback point, not a copy of current state"))


def run_all(base):
    """Run every gate against a delivery tree rooted at `base`/assets/day4. Returns findings list."""
    day4 = os.path.join(base, "assets", "day4")
    root = base
    findings = []
    parts = manifest = audit = None
    pj = os.path.join(day4, "AnimalParts.json")
    if os.path.exists(pj):
        try:
            parts = json.load(open(pj, encoding="utf-8"))
        except Exception as exc:
            findings.append(("animal_recipe", "FAIL", f"AnimalParts.json invalid JSON: {exc}"))
    mj = os.path.join(day4, "animals", "manifest.json")
    if os.path.exists(mj):
        manifest = json.load(open(mj, encoding="utf-8"))
    else:
        findings.append(("species_completeness", "FAIL", "animals/manifest.json missing"))
    aj = os.path.join(day4, "animals", "rig-audit.json")
    if os.path.exists(aj):
        audit = json.load(open(aj, encoding="utf-8"))
    check_recipe(parts, findings, "animal_recipe")
    check_species_completeness(parts, manifest, findings)
    check_rig_evidence(audit, manifest, findings)
    check_fbx(os.path.join(day4, "exports", "animals"), "animal_fbx", findings)
    check_template_animations(day4, findings)
    check_environment(day4, findings)
    check_rojo_primitive_distinction(day4, findings)
    check_world_model(root, day4, findings)
    check_animal_assets(day4, manifest, findings)
    check_backups(root, day4, findings)
    findings.append(("studio_import", "UNVERIFIED",
                     "Roblox Studio import of real animal FBX and env FBX: not performed at validation time. "
                     "No runtime/performance claims may be made from this package."))
    findings.append(("integration_followup", "PENDING",
                     "Canonical-path integration for UI and the DayFour rebuild remains outstanding. "
                     "This validator does not claim either is complete; no active-worker polling is performed."))
    findings.append(("recipe_fidelity", "UNVERIFIED",
                     "Known art limitation (animal worker report): dragon wing membranes degenerate to Block "
                     "envelopes in the Part recipe; shared anatomy across species; occasional low contrast."))
    return findings


def self_test():
    """Negative tests: the validator MUST reject missing species and malformed dimensions."""
    base = DAY4.replace(os.sep, "/")
    sys.stderr.write("self-test: rebuilding fixtures in temp tree... ")
    ok = True
    import shutil

    def fixture(mutate):
        tmp = tempfile.mkdtemp(prefix="ts_d4_selftest_")
        d4 = os.path.join(tmp, "assets", "day4")
        os.makedirs(d4)
        shutil.copy(os.path.join(DAY4, "AnimalParts.json"), os.path.join(d4, "AnimalParts.json"))
        os.makedirs(os.path.join(d4, "animals"))
        shutil.copy(os.path.join(DAY4, "animals", "manifest.json"), os.path.join(d4, "animals", "manifest.json"))
        shutil.copy(os.path.join(DAY4, "animals", "rig-audit.json"), os.path.join(d4, "animals", "rig-audit.json"))
        os.makedirs(os.path.join(d4, "map"))
        shutil.copy(os.path.join(DAY4, "map", "asset_manifest.json"), os.path.join(d4, "map", "asset_manifest.json"))
        mutate(tmp, d4)
        return tmp

    # case 1: species removed (Rabbit recipe + manifest appearances dropped)
    def drop_species(tmp, d4):
        pp = os.path.join(d4, "AnimalParts.json")
        data = json.load(open(pp, encoding="utf-8"))
        del data["Rabbit"]
        json.dump(data, open(pp, "w", encoding="utf-8"))
        mp = os.path.join(d4, "animals", "manifest.json")
        man = json.load(open(mp, encoding="utf-8"))
        man["appearances"] = [a for a in man["appearances"] if a["species"] != "Rabbit"]
        man["speciesCount"] = len(man["appearances"]) and len({a["species"] for a in man["appearances"]})
        man["appearanceCount"] = len(man["appearances"])
        json.dump(man, open(mp, "w", encoding="utf-8"))

    f1 = run_all(fixture(drop_species))
    r1 = any(f[1] == "FAIL" and f[0] in ("species_completeness", "animal_recipe") for f in f1)
    # case 2: malformed dimensions (zero size, 2-vector position, color out of range)
    def break_dims(tmp, d4):
        pp = os.path.join(d4, "AnimalParts.json")
        data = json.load(open(pp, encoding="utf-8"))
        body = [p for p in data["Fox"]["Wild"] if p["name"] == "Body"][0]
        body["size"] = [0, 2, 3]
        body["position"] = [1, 2]
        body["color"] = [2, 0, 0]
        json.dump(data, open(pp, "w", encoding="utf-8"))

    f2 = run_all(fixture(break_dims))
    r2 = any(f[1] == "FAIL" and f[0] == "animal_recipe" and "Fox" in f[2] for f in f2)
    # case 3: control — untouched recipe+species+rig must not fail those gates
    f3 = run_all(fixture(lambda t, d: None))
    r3 = not any(f[1] == "FAIL" and f[0] in ("animal_recipe", "species_completeness", "rig_evidence") for f in f3)

    for name, passed in (("reject missing species", r1), ("reject malformed dimensions", r2),
                         ("control pass on clean subset", r3)):
        line = f"  {name}: {'REJECTED OK' if passed or not name.startswith('control') else 'ERROR'}"
        if not passed:
            line = f"  {name}: VALIDATOR FAILED ITS JOB"
            ok = False
        print(line)
    print("self-test:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main():
    if "--self-test" in sys.argv:
        return self_test()
    findings = run_all(ROOT)
    n = lambda s: sum(1 for f in findings if f[1] == s)
    inv = {
        "validator": "assets/day4/scripts/validate_delivery.py",
        "root": ROOT,
        "counts": {"FAIL": n("FAIL"), "UNVERIFIED": n("UNVERIFIED"), "PENDING": n("PENDING"),
                   "MINOR": n("MINOR"), "PASS": n("PASS"), "INFO": n("INFO")},
        "verdict": "REJECT" if n("FAIL") else ("PENDING" if n("PENDING") else
                   "PASS WITH UNVERIFIED ITEMS" if n("UNVERIFIED") else "PASS"),
        "findings": [{"gate": g, "severity": s, "detail": d} for g, s, d in findings],
    }
    out = os.path.join(DAY4, "validation_inventory.json")
    json.dump(inv, open(out, "w", encoding="utf-8"), indent=2)
    for g, s, d in findings:
        if s in ("FAIL", "UNVERIFIED", "PENDING", "MINOR"):
            print(f"[{s}] {g}: {d}")
    print(f"\nverdict: {inv['verdict']}  ({n('FAIL')} FAIL, {n('UNVERIFIED')} UNVERIFIED, "
          f"{n('PENDING')} PENDING, {n('MINOR')} MINOR, {n('PASS')} PASS)")
    print("inventory written: " + out)
    return 1 if n("FAIL") else 0


if __name__ == "__main__":
    sys.exit(main())

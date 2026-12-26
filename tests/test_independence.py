#!/usr/bin/env python3
"""The guard must be watched refusing -- and allowing -- something real.

v1 of this suite (2026-07-28) passed 5/5 on a host with NO agent binaries: its
allowed-path case dispatched a live lane, quorum swallowed the FileNotFoundError,
and the test only asserted that no IndependenceError was raised. Reported by the
Decatron desk (U-1) and reproduced by Delta. v2 ran a stub harness and asserted
the dispatch actually ran.

v2 still accepted ANY IndependenceError as proof of the rule it named, so a
routed lane relabelled into the same family passed "routed alias refused" for the
wrong reason, and no test put a routed lane on the PRODUCING side (grok-4.7
cross-family read, 2026-10-08). v3: every refusal asserts the exact rule that
fired; each attack from that read is a test; ROSTER and the family table are
deep-restored; no test dispatches a real agent CLI.
"""
import calendar, contextlib, copy, hashlib, io, json, os, pathlib, re, subprocess, sys, tempfile, shutil, time, dataclasses
QDIR = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(QDIR))
import quorum
from quorum import (Op, ROSTER, IndependenceError, OVERSEER_FAMILY, ROUTED, UNKNOWN, Harness,
                    RoutedFamilyError, UnknownFamilyError, SameFamilyError,
                    OverseerFamilyError, RecordMismatchError, MODEL_FAMILIES, PROBE_RECIPES,
                    resolve, vet)

FAILS = []
def check(name, fn):
    saved = copy.deepcopy(ROSTER)                          # U-6 + grok S3: objects, not just keys
    saved_tab, saved_rec = list(MODEL_FAMILIES), copy.deepcopy(PROBE_RECIPES)
    saved_alias = set(quorum.ROUTED_ALIASES)
    saved_more = copy.deepcopy((quorum.LINEAGE_TOKENS, quorum.VENDOR_FAMILIES,
                                quorum.UNRESOLVABLE, quorum.UNRESOLVABLE_VENDORS, quorum.ALSO))
    try:
        fn(); print(f"  PASS  {name}")
    except AssertionError as e:
        FAILS.append(name); print(f"  FAIL  {name}: {e}")
    except Exception as e:                                 # U-6: a crash is a recorded failure
        FAILS.append(name); print(f"  FAIL  {name}: unexpected {type(e).__name__}: {e}")
    finally:
        ROSTER.clear(); ROSTER.update(saved)
        MODEL_FAMILIES[:] = saved_tab
        PROBE_RECIPES.clear(); PROBE_RECIPES.update(saved_rec)
        quorum.ROUTED_ALIASES.clear(); quorum.ROUTED_ALIASES.update(saved_alias)
        for live, kept in zip((quorum.LINEAGE_TOKENS, quorum.VENDOR_FAMILIES,
                               quorum.UNRESOLVABLE, quorum.UNRESOLVABLE_VENDORS, quorum.ALSO), saved_more):
            live.clear(); (live.update if isinstance(live, dict) else live.extend)(kept)

def run(name, body):
    def wrapped():
        with tempfile.TemporaryDirectory() as root:      # U-6: always cleaned
            body(root)
    check(name, wrapped)

def stub(name, family, model, script="echo stub-dispatch-ok #{prompt}"):
    """A runnable lane: bash runs `script`; the trailing --model pin is what resolve()
    reads (bash -c ignores it as $0/$1)."""
    return Harness(name, family, ["bash", "-c", script, "--model", model],
                   web=False, shell=True, cost="free")

def setup(root):
    """Two pinned stub families, A and B. Returns an Op holding a real job 'w' by A."""
    MODEL_FAMILIES[:0] = [("stuba-", "stuba"), ("stubb-", "stubb")]
    ROSTER["a"] = stub("a", "stuba", "stuba-1")
    ROSTER["b"] = stub("b", "stubb", "stubb-1")
    o = Op("t", root=root)
    o.dispatch("w", "x", "a", min_bytes=1)
    return o

def refuses(exc, fn, msg):
    try:
        fn()
    except IndependenceError as e:
        assert type(e) is exc, f"{msg}: refused, but by {type(e).__name__}, not {exc.__name__}: {e}"
        return
    raise AssertionError(f"{msg}: ALLOWED")

# --- the allowed path is real -------------------------------------------------------------
def stub_is_runnable(root):
    assert shutil.which("bash"), "bash not found -- the allowed-path tests would be vacuous"

def cross_family_actually_dispatches(root):
    o = setup(root)
    j = o.dispatch("m", "x", "b", verifies="w", min_bytes=1)
    assert j["exit"] == 0, f"stub dispatch did not run (exit {j['exit']})"
    assert not j["blocked"] and j["bytes"] > 0, "stub dispatch produced nothing"
    assert "stub-dispatch-ok" in pathlib.Path(j["output"]).read_text(), "output is not the stub's"

# --- each rule, by name ------------------------------------------------------------------
def same_family_refused(root):
    o = setup(root); ROSTER["a2"] = stub("a2", "stuba", "stuba-2")
    refuses(SameFamilyError, lambda: o.dispatch("m", "x", "a2", verifies="w"), "stuba verifying stuba")

def same_family_ignores_case_and_space(root):
    o = setup(root); ROSTER["a3"] = stub("a3", " STUBA ", "STUBA-3")
    refuses(SameFamilyError, lambda: o.dispatch("m", "x", "a3", verifies="w"), "' STUBA ' verifying stuba")

def overseer_family_refused(root):
    o = setup(root); ROSTER["self"] = stub("self", OVERSEER_FAMILY, "claude-opus-5-5")
    refuses(OverseerFamilyError, lambda: o.dispatch("m", "x", "self", verifies="w"), "overseer family")

def explicit_overseer_is_used(root):
    o = setup(root); o.overseer = "stubb"
    refuses(OverseerFamilyError, lambda: o.dispatch("m", "x", "b", verifies="w"), "Op(overseer=stubb)")

def an_overseers_family_must_be_known(root):
    """Up to v0.3 a word that the table does not have matched no verifier, and the gate was off."""
    R = ROSTER; R["self"] = stub("self", OVERSEER_FAMILY, "claude-opus-5-6"); R["moon"] = stub("moon", "k3", "kimi-code/k3")
    for lane, words in (("self", ("anthropc", "claude", "claude-opus-5-6", "Claude Opus 5.6", "", " ", None, "nobody", "unknown", "routed-unknown", "anthrop\u0456c")),
                        ("moon", ("kimi", "moonshotai", "Kimi K3", "kimi-code/k3")), ("agy", ("google", "gemma")), ("qoder", ("alibaba", "kimi"))):
        for word in words:
            for work in (R["devin"], "openai"):
                refuses(UnknownFamilyError, lambda: vet(R[lane], work, overseer=word), f"{lane} under the overseer {word!r}")
            try: vet(R[lane], "openai", overseer=word)
            except UnknownFamilyError as e: said = str(e)
            assert f"the overseer's family is given as {word!r}, which" in said and "Give one of: anthropic, deepseek, " in said and ", k3, " in said and UNKNOWN not in said.split("Give one of")[1], said
    refuses(UnknownFamilyError, lambda: vet(R["qoder"], R["qoder"], overseer="kimi"), "an overseer nobody knows, and one family")     # and no lane is suggested, which might be the overseer's
    for word in ("anthropic", " Anthropic ", "k3", "K3 "): vet(R["qoder"], R["devin"], overseer=word)
    R["any"] = stub("any", ROUTED, "auto")                                     # a side of the pair that is routed or unknown is said first
    for lane, work, exc, words in (("any", "openai", RoutedFamilyError, "routed alias"), ("qoder", ROUTED, RoutedFamilyError, "routed alias"), ("kimi", "openai", UnknownFamilyError, "no model pinned"), ("qoder", "nobody", UnknownFamilyError, "family 'nobody' is not one")):
        try: vet(R[lane], work if work in ("openai", ROUTED, "nobody") else R[work], overseer="kimi"); raise AssertionError((lane, work))
        except (RoutedFamilyError, UnknownFamilyError) as e: assert type(e) is exc and words in str(e) and "overseer's family is given" not in str(e), (lane, work, e)
    MODEL_FAMILIES.extend([("odd-", UNKNOWN), ("any-", ROUTED)])               # a table may say so of a line, and it is still no lab
    for word in (UNKNOWN, ROUTED): refuses(UnknownFamilyError, lambda: vet(R["qoder"], R["devin"], overseer=word), f"an overseer of family {word}")
    refuses(OverseerFamilyError, lambda: vet(R["moon"], "openai", overseer="K3 "), "Kimi under Kimi")
    o = setup(root); o.overseer = "kimi"
    refuses(UnknownFamilyError, lambda: o.dispatch("m", "x", "b", verifies="w"), "Op(overseer=kimi)")
    o.dispatch("w2", "x", "a", min_bytes=1); assert pathlib.Path(o.jobs["w2"]["output"]).read_text().startswith("stub-dispatch-ok"), "work that checks nothing is still done"
    for word, code in (("kimi", 1), ("k3", 0)):
        r = subprocess.run([sys.executable, str(QDIR / "quorum.py"), "--check", "qoder", "gemini", "--overseer", word], capture_output=True, text=True)
        assert r.returncode == code and ("REFUSED [UnknownFamilyError]" in r.stdout and "given as 'kimi'" in r.stdout if code else "ALLOWED" in r.stdout), (word, r.returncode, r.stdout, r.stderr)

def every_line_of_the_table_is_a_name_too(root):
    """A line that the table resolves and that nothing would see in another lab's id lets that id check its own kin."""
    left = [p for p, _ in MODEL_FAMILIES]
    for m in ("qwen3-8b", "kimi-k2.6", "k3", "glm-5.3", "deepseek-v4", "minimax-m2", "gemini-4-neon", "gemini-helium", "gemma-4", "diffusiongemma-1", "swe-2.1", "swe-2", "claude-opus-5-6", "opus",
              "sonnet", "haiku", "fable", "gpt-oss-120b", "gpt-6-astra", "codex", "grok-4.7", "llama-4", "muse-1", "nemotron-3-super", "mistral-3", "mercury-2", "seed-2", "doubao-2", "nova-pro", "ergo-1.0", *(f"hy{n}" for n in range(10)),
              "hy3-pro", "hunyuan-t1", "laguna-1", "ling-3", "mimo-2"):
        pat, fam = next((p, f) for p, f in MODEL_FAMILIES if re.match(p, m)); left = [p for p in left if p != pat]
        labs = {fam, *quorum.also(m)}; other = "gpt-5" if fam != "openai" else "qwen3"
        assert quorum.classify(m) == (fam, "pinned"), (m, quorum.classify(m))
        for joint in (f"{other}-{m}", f"{other}-max{m}", f"{other}-1{m}", f"{m}/{other}", f"somehost/my-{m}/{other}"):
            f, why = quorum.classify(joint); assert f == UNKNOWN and "two lineages" in why and any(l in why for l in labs), (joint, f, why)
    assert not left, f"no id here for {left}"

def every_entry_of_the_tables_has_a_row(root):
    """Each name is written here once more and not read from the table: with an entry gone, or given to another lab, a row fails. Until 26 December 2026
    phi, mixtral, poolside, thudm and eight of the ten routers had none, which somebody else's planted faults showed and my own did not."""
    for lab, names in {"qwen": "qwen qwq qvq tongyi", "k3": "kimi k3 k2 moonlight", "glm": "glm codegeex cogvlm cogagent", "deepseek": "deepseek", "minimax": "minimax abab", "gemini": "gemini gemma diffusiongemma learnlm lyria imagen veo",
                       "anthropic": "claude opus sonnet haiku fable", "openai": "gpt codex whisper sora o1 o3 o4", "grok": "grok", "meta": "llama muse", "nemotron": "nemotron minitron nemo cosmos",
                       "mistral": "mistral mixtral ministral devstral codestral magistral pixtral voxtral mathstral", "nova": "nova ergo titan", "inception": "mercury", "seed": "seed doubao bagel ui-tars uitars", "solar": "solar",
                       "microsoft": "phi wizardlm bitnet", "hunyuan": "hunyuan hy3 hy-mt", "laguna": "laguna", "ling": "ling ring ming", "mimo": "mimo", "swe": "swe"}.items():
        host, own = ("glm-5", "glm") if lab == "qwen" else ("qwen3-8b", "qwen")
        for name in names.split():
            f, why = quorum.classify(f"{host}-{name}"); assert f == UNKNOWN and why.startswith(f"names two lineages ({own} and {lab})"), (name, f, why)
    models = {"openai": "gpt-5", "gemini": "gemini-3-pro", "meta": "llama-4-maverick", "nemotron": "nemotron-3-super", "mistral": "mistral-large-4-0", "anthropic": "claude-opus-5", "grok": "grok-4.7", "qwen": "qwen3-8b", "k3": "kimi-k3", "deepseek": "deepseek-v4",
              "glm": "glm-5", "minimax": "minimax-m3", "seed": "seed-2-1-turbo", "nova": "ergo-1.0", "hunyuan": "hy3", "laguna": "laguna-s-2.1", "ling": "ling-3.2-air", "mimo": "mimo-v2.5", "inception": "mercury-2.5", "microsoft": "phi-4", "swe": "swe-2"}
    for lab, firms in {"openai": "openai", "gemini": "google deepmind google-deepmind", "meta": "meta meta-llama facebook meta-ai", "nemotron": "nvidia", "mistral": "mistralai", "anthropic": "anthropic", "grok": "x-ai xai-org", "qwen": "qwen alibaba-nlp",
                       "k3": "moonshotai moonshot", "deepseek": "deepseek deepseek-ai", "glm": "z-ai zai-org thudm zhipuai zhipu", "minimax": "minimax minimaxai", "seed": "bytedance-seed bytedance", "nova": "amazon", "hunyuan": "tencent",
                       "laguna": "poolside poolsideai", "ling": "inclusionai", "mimo": "xiaomi", "inception": "inception inceptionlabs", "microsoft": "microsoft", "swe": "cognition cognition-ai"}.items():
        host, own = ("glm-5", "glm") if lab == "qwen" else ("qwen3-8b", "qwen")
        for firm in firms.split():
            f, why = quorum.classify(f"{firm}/{host}"); assert f == UNKNOWN and (f"vendor path {firm} is {lab}; the model line is {own}" in why or f"({own} and {lab})" in why), (firm, f, why)
            letters = re.sub("[^a-z]", "", firm)                          # however its letters are parted: then no name of a model line stands in it, and the entry alone sees it
            for path in (".".join(letters), "-".join(letters), "_".join(letters), f"openrouter/{' '.join(letters)}"):
                f, why = quorum.classify(f"{path}/{host}"); assert f == UNKNOWN and f" is {lab}; the model line is {own}" in why, (path, f, why)
                assert quorum.classify(f"{path}/{models[lab]}")[0] == (lab if lab != "microsoft" else UNKNOWN), (path, quorum.classify(f"{path}/{models[lab]}"))
            for whose, m in models.items():                              # its own is its own, whatever host stands before it, and nobody else's is; for Microsoft's, quorum vouches for none
                for path in (firm, f"openrouter/{firm}"): assert quorum.classify(f"{path}/{m}")[0] == (lab if whose == lab and lab != "microsoft" else UNKNOWN), (path, m, quorum.classify(f"{path}/{m}"))
    for alias in "auto ultimate performance efficient lite sonus cantus adaptive fusion default".split():
        for m in (alias, alias.upper(), f"somehost/{alias}", f"openai/{alias}"): assert quorum.classify(m) == (ROUTED, "a routed alias"), (m, quorum.classify(m))

def a_name_begins_and_ends_where_its_line_says(root):
    """Of the table's lines some want a number, some a dash, and some are the whole of a name: each with all that may follow it, and with what may not."""
    fam = quorum.model_family
    for line, lab in (("qwen", "qwen"), ("glm-", "glm"), ("gemini-", "gemini"), ("gemma-", "gemini"), ("swe-", "swe"), ("gpt-", "openai"), ("grok-", "grok"), ("ergo-", "nova"), ("hy", "hunyuan")):
        for number in ("3", "12", "3.5", "3.12", "31.25"):
            for end in ("", "-max", ":free", "+x", "_x", " x"): assert quorum.classify(line + number + end) == (lab, "pinned"), (line + number + end, quorum.classify(line + number + end))
            for run in ("x", "foo", "x-max", "@x", "(x)", "~x", "[1m]"): assert fam(line + number + run) == UNKNOWN, (line + number + run, quorum.classify(line + number + run))
        for m in (f"{line}x", f"{line}x-3", f"my-{line}3", f"my{line}3"): assert fam(m) == UNKNOWN, (m, quorum.classify(m))
    for line, lab in (("kimi", "k3"), ("deepseek", "deepseek"), ("minimax", "minimax"), ("diffusiongemma", "gemini"), ("claude", "anthropic"), ("gpt-oss", "openai"), ("llama", "meta"), ("muse", "meta"), ("mistral", "mistral"), ("mercury", "inception"),
                      ("seed", "seed"), ("doubao", "seed"), ("nova", "nova"), ("hunyuan", "hunyuan"), ("laguna", "laguna"), ("ling", "ling"), ("mimo", "mimo")):
        for m in (f"{line}-x", f"{line}-4-x", f"{line}_x", f"{line} x", f"host/{line}-x:free"): assert quorum.classify(m) == (lab, "pinned"), (m, quorum.classify(m))
        for m in (line, f"{line}x", f"{line}x-1", f"{line}.x", f"{line}:x", f"my-{line}-x", f"my{line}-x"): assert fam(m) == UNKNOWN, (m, quorum.classify(m))
    for line, lab in (("k3", "k3"), ("opus", "anthropic"), ("sonnet", "anthropic"), ("haiku", "anthropic"), ("fable", "anthropic"), ("codex", "openai"), ("swe", "swe")):
        assert fam(line) == fam(line.upper()) == fam(f"host/{line}") == lab, (line, quorum.classify(line))
        for m in (f"{line}-x", f"{line}x", f"{line}:x", f"my-{line}", f"my{line}"): assert fam(m) == UNKNOWN, (m, quorum.classify(m))
    for line in "3-nano 3-super 3-ultra 3.5-super 3-5-super 3.5-lightning 3-5-lightning 3.5-bolt 3-5-bolt nano-9b-v2 nano-12b-v2 cascade-2 mini-4b".split():
        for end in ("", "-x", "_x", ":free", "+x"): assert quorum.classify(f"nemotron-{line}{end}") == ("nemotron", "pinned"), (line, end, quorum.classify(f"nemotron-{line}{end}"))
        for m in (f"nemotron-{line}x", f"nemotron-{line}.1", f"nemotron-{line}@x", f"my-nemotron-{line}", f"nemotron{line}"): assert fam(m) == UNKNOWN, (m, quorum.classify(m))

def a_firms_name_counts_as_a_part_of_the_path_alone(root):
    for m, fam in (("google-vertex/claude-opus-5-6", "anthropic"), ("amazon-bedrock/claude-opus-5-6", "anthropic"), ("azure/openai/gpt-5", "openai"), ("nvidia-nim/gpt-oss-120b", "openai"), ("xai/grok-4.7", "grok"),
                   ("kimi-k3-openai", "k3")):                                # the README says that the last is left open
        assert quorum.classify(m) == (fam, "pinned"), (m, quorum.classify(m))
    f, why = quorum.classify("sambanova/deepseek-v4-pro"); assert f == UNKNOWN and "nova" in why, (f, why)

def what_only_an_odd_spelling_shows(root):
    """51 breaks of the code had passed every test here, each with a reason why it can change nothing. Strings drawn from the patterns themselves
    proved fifteen of the reasons wrong (26 December 2026). No model or program is known by these spellings; what quorum says of them is fixed all the same."""
    for m, base in (("qwen/nemotron-terminal-8b", "Qwen"), ("qwen/nemotron-3-rerank-8b", "Mistral's Ministral 3"), ("qwen/nemotron-3-content-safety", "Google's Gemma 3"), ("qwen/nemotron-3.5-bolt.e4b", "Google's Gemma 4")):
        f, why = quorum.classify(m); assert f == UNKNOWN and why.startswith(f"built on {base}, "), (m, f, why)                  # a qwen in the path makes no Nemotron Qwen's own
    for m in ("my-kimi-dev-72b", "huihui-nemotron-terminal-8b", "x-deepseek-ocr-2"): assert quorum.classify(m) == (UNKNOWN, "not in MODEL_FAMILIES"), (m, quorum.classify(m))      # a base is told of an id that begins with the name
    assert quorum.classify("deepseek-r1-7.b") == ("deepseek", "pinned"), quorum.classify("deepseek-r1-7.b")                  # a size has a figure after its point
    of = lambda *more: resolve(Harness("o", "openai", ["codex", "-m", "gpt-5", *more], True, True, "free")).family
    for more in (["-_models", "high"], ["-_model", "gpt-5-mini"], ["--small-model2", "gpt-5-mini"], ["--x-model2", "high"], ["-vvvvmkimi-k3"]): assert of(*more) == "openai", more      # the last is a limit, and the README names it
    for more in (["-_model", "kimi-k3"], ["--x-model2", "kimi-k3"], ["-vvvvm", "kimi-k3"], ["-vvvmkimi-k3"]): assert of(*more) == UNKNOWN, more

def routed_alias_refused_as_verifier(root):
    o = setup(root)
    refuses(RoutedFamilyError, lambda: o.dispatch("m", "x", "qoder-ultimate", verifies="w"),
            "shipped qoder-ultimate as verifier")

def routed_alias_refused_as_producer(root):
    o = setup(root); ROSTER["r"] = stub("r", "stuba", "Ultimate")
    j = o.dispatch("rw", "x", "r", min_bytes=1)
    assert j["family"] == ROUTED, f"routed producer recorded as {j['family']!r}"
    refuses(RoutedFamilyError, lambda: o.dispatch("m", "x", "b", verifies="rw"), "verifying routed work")

def relabelled_routed_lane_still_routed(root):
    ROSTER["qoder-ultimate"] = dataclasses.replace(ROSTER["qoder-ultimate"], family="qwen")
    assert resolve(ROSTER["qoder-ultimate"]).family == ROUTED, "relabel to qwen hid the router"
    o = setup(root)
    refuses(RoutedFamilyError, lambda: o.dispatch("m", "x", "qoder-ultimate", verifies="w"), "relabelled")

def new_lane_on_routed_alias_refused(root):
    ROSTER["qoder-auto"] = Harness("qoder-auto", "qwen", ["qodercli", "-m", "Auto", "-p", "{prompt}"],
                                   web=True, shell=True, cost="free")
    o = setup(root)
    refuses(RoutedFamilyError, lambda: o.dispatch("m", "x", "qoder-auto", verifies="w"), "qoder -m Auto")

def routed_label_variants(root):
    for lab in ("routed-unknown ", "ROUTED-UNKNOWN", "routed unknown", "routed  unknown", "routed_ unknown"):
        h = dataclasses.replace(ROSTER["qoder-ultimate"], family=lab)
        assert resolve(h).family == ROUTED, f"{lab!r} not treated as routed"
        assert resolve(dataclasses.replace(ROSTER["qoder"], family=lab)).family == ROUTED, f"{lab!r}: a lane that calls itself routed is that, though its pin is one model"

def argv_pin_cannot_be_edited(root):
    try:
        ROSTER["qoder"].argv[2] = "Ultimate"
        raise AssertionError("argv is mutable -- a pin can be retargeted under its label")
    except TypeError:
        pass

def unpinned_lane_refused(root):
    o = setup(root)
    refuses(UnknownFamilyError, lambda: o.dispatch("m", "x", "kimi", verifies="w"), "unpinned kimi")

def odd_pin_spellings_refused(root):
    for argv in (["x", "-mKimi-K3", "-m", "Qwen3.8-Max"], ["x", "-m", "Qwen3.8-Max", "--model Kimi-K3"],
                 ["x", "-m", "Qwen3.8-Max", "--model=Kimi-K3"], ["x", "-m", "Qwen3.8-Max", "-m", "GLM-5.3"],
                 ["x", "-vm", "Kimi-K3", "-m", "Qwen3.8-Max"], ["x", "-m", "Qwen3.8-Max", "-Qxvm", "Kimi-K3"],
                 *(["x", "-m", "Qwen3.8-Max", *more] for more in (["-vm=Kimi-K3"], ["-vm=some-model"], ["-vm", "some-model"], ["-vm Kimi-K3"], ["-vmKimi-K3"], ["-vmkimi-k3"], ["-1m", "Kimi-K3"], ["-M", "Kimi-K3"], ["-M=Kimi-K3"], ["-MKimi-K3"], ["-m Kimi-K3"],
                   ["--m", "Kimi-K3"], ["--m=Kimi-K3"], ["--mo", "Kimi-K3"], ["--mod", "Kimi-K3"], ["--mod=Kimi-K3"], ["--mod Kimi-K3"], ["--MODEL", "Kimi-K3"], ["--Model=Kimi-K3"], ["--models", "Kimi-K3"], ["-model", "Kimi-K3"],
                   ["--fallback-model", "Kimi-K3"], ["--fallback-model=Kimi-K3"], ["--small-fast-model", "Kimi-K3"], ["-fallback-model", "Kimi-K3"], ["-c", "model=Kimi-K3"], ["-c", 'model = "Kimi-K3"'], ["-c", "profiles.a.model=x"], ["-c", "review_model=x"], ["--config=model=Kimi-K3"], ["-cmodel=Kimi-K3"], ["-c", "x={model=Kimi-K3}"],
                   ["--extra-body-json", '{"model": "kimi-k3"}'], ["--extra-body-json", ' {"models": ["kimi-k3"]}'], ["--extra-body-json", '{\n "reasoning": {},\n "model" : "kimi-k3"}'], ['--extra-body-json={"model":"kimi-k3"}'], ["--settings", '{"env": {"ANTHROPIC_MODEL": "kimi-k3"}}'],
                   ["--weak_model", "Kimi-K3"], ["--weak_model=Kimi-K3"], ["-weak_model", "x"], ["-c", "model_name=x"], ["-c", "model-id = x"], ["-c", "model.name=x"], ["--config", "model:Kimi-K3"], ["--config", "model: x"], ["--config", "a.modelId: x"],
                   ["--data", "{'model': 'kimi-k3'}"], ["--data", '{"modelId":"kimi-k3"}'], ["--data", '{"model_id": "x"}'], ["--data", '{"model-name": "x"}'], ["--model_name", "x"], ["-pmo4"], ["-vpmo3-mini"], ["-abcmo1"], ["-PMO4"], ["-gemini-3-pro"], ["-gemma4"],
                   ["--fallback-models", "x"], ["--fallback-models=x"], ["--backup_models", "x"], ["--weak_model_id", "x"], ["--weak-model-id=x"], ["-c", '"model"="x"'], ["-c", " model=x"], ["-c", "\tmodel: x"], ["-c", 'a={ model = "x" }'], ["-c", "a={b=1, model = x}"], ["-c", 'a={"b"={model="x"}}'], ["-c", '"a.model" : x'],
                   ["-1mKimi-K3"], ["-2mo3"], ["-abmo4"], ["-xMo4"], ["-c", '"a"={model="x"}'], ["-c", "'a'={model='x'}"], ["-c", 'a.b={model="x"}'], ['-a={"model": "x"}'], ["--data", "{{model: x}}"], ["{\n \"model\": \"x\"}"],
                   ["-Qxvm", "x"], ["-1m", "x"], ["--mo", "x"], ["--m", "x"], ["--mod=x"], ["--fallback-models x"], ["--config=model=x"], ["-cmodel=x"], ["-c", "'model'='x'"], ["--data", '{"modelId":"x"}'], ["--data", '{"model.id": "x"}'], ["--data", '{"a.model": "x"}'], ["--data", '{"a-model": "x"}'])),
                 ["env", "MODEL_ID=Kimi-K3", "x", "-m", "Qwen3.8-Max"], ["env", "MODELNAME=Kimi-K3", "x", "-m", "Qwen3.8-Max"],
                 ["env", "OPENAI_MODEL=Kimi-K3", "x", "-m", "Qwen3.8-Max"], ["env", "MODEL=Kimi-K3", "x", "-m", "Qwen3.8-Max"]):
        r = resolve(Harness("o", "qwen", argv, True, True, "free"))
        assert r.family == UNKNOWN, f"{argv} resolved {r.family!r}"
        alike = [re.sub("(?i)kimi-k3|some-model", "zephyr-7b", a) for a in argv]           # and with a model that the table does not know, which the spelling alone can show
        if alike != argv and not re.fullmatch("-[v1]mzephyr-7b", alike[-1]): assert resolve(Harness("o", "qwen", alike, True, True, "free")).family == UNKNOWN, f"{alike} was seen for the model's name alone"
    for argv in (["x", "--max-output-tokens", "8", "-m", "Qwen3.8-Max"], ["x", "-prism", "-m", "Qwen3.8-Max"], ["x", "-p", "a poem", "-m", "Qwen3.8-Max", "--rm", "a-vm", "-vmx"],
                 *(["x", "-m", "Qwen3.8-Max", *more] for more in (["--mode", "plan"], ["--mode=plan"], ["-stream"], ["-system", "you"], ["--max-turns", "3"], ["-c", "model_reasoning_effort=high"], ["-c", "model_provider=x"], ["--no-models-cache"], ["--remodel"], ["--md"], ["--md", "x"], ["--extra-body-json", '{"reasoning": {"effort": "high"}}'], ["-p", 'a case {"model": "x"}'], ["-p", "models = 3"],
                   ["-p", "what model = that is"], ["-p", "a -vm and --model"], ["-p", "Kimi-K3 wrote this"], ["--api-key-env", "KIMI_API_KEY"], ["-prompt", "x"], ["-prompt=x"], ["-cmo2"], ["-xo4"], ["-abcdmo4"], ["--data", '{"model_family": "x"}'], ["--data", '{"modelled": 1}'], ["--data", '{"model_names": []}'], ["-c", "model_ids=3"], ["-c", "model.names=3"], ["-c", "model id=3"], ["--remodel", "x"], ["--re_modelled", "x"], ["--backup-models-cache"], ["--backup_modelx", "x"], ["-c", "a={ mode = 1 }"], ["-c", "a={b=1, modelled=2}"], ["-timing"], ["-warming"], ["-naming"], ["-forming"], ["-xmK"], ["-xmi"], ["-1m2"], ["http://host/model:8000"], ["--", "-"], ["-"], ["--"], [""]))):
        assert resolve(Harness("o", "qwen", argv, True, True, "free")).family == "qwen", f"a flag that names no model broke the pin: {argv}"

def label_contradicting_pin_refused(root):
    o = setup(root); ROSTER["liar"] = stub("liar", "stubb", "stuba-9")   # says stubb, runs stuba
    refuses(UnknownFamilyError, lambda: o.dispatch("m", "x", "liar", verifies="w"), "label vs pin")
    for label in ("unknown", "UNKNOWN ", "", "made-up", "kimi", "glm"):      # a lane that says "unknown" of itself does not become its pin's
        r = resolve(Harness("x", label, ["x", "-m", "qwen3-8b"], True, True, "free")); assert r.family == UNKNOWN and r.why.startswith(f"declared {label!r} but pin 'qwen3-8b' is family 'qwen'"), (label, r)

def unrecognised_model_refused(root):
    for mid in ("zephyr-7b", "nemotronx", "some/new-model", "gptx", "opus-x", "swe-xyz", "codexified",
                "gpt-5foo", "qwen3foo", "gemini-3foo", "grok-4x", "hy3x", "glm-5z", "swe-1x",
                "gemini-heliumx", "gemini-neon", "ergo", "ergo-x", "ergo-1.0x"):
        assert quorum.model_family(mid) == UNKNOWN, f"{mid!r} defaulted to {quorum.model_family(mid)!r}"
    o = setup(root); ROSTER["new"] = stub("new", "zephyr", "zephyr-7b")
    refuses(UnknownFamilyError, lambda: o.dispatch("m", "x", "new", verifies="w"), "id not in table")

# Every pin the Decatron engine fielded on 2026-10-09 (decatron/lanes.json @49308b9),
# with the family it must resolve to. "gemini" for Gemma, "meta" for Llama/Muse and
# "openai" for gpt-oss are the lab rule, not the engine's labels.
FLEET = {
    "swe-1-7": "swe", "swe-2-1-max": "k3", "gemini-3.6-flash-high": "gemini", "Qwen3.8-Max": "qwen", "kimi-code/k3": "k3",
    "kimi-code/kimi-for-coding": "k3", "meta/llama-3.1-70b-instruct": "meta", "openai/gpt-oss-120b": "openai",
    "nvidia/nemotron-3-super-120b-a12b": "nemotron", "thinkingmachines/inkling": UNKNOWN,
    "nvidia/nemotron-3-ultra-550b-a55b": "nemotron", "nvidia/nemotron-3-ultra-550b-a55b:free": "nemotron",
    "google/diffusiongemma-26b-a4b-it": "gemini", "nvidia/nemotron-3.5-lightning-30b-a3b": "nemotron",
    "meta/muse-glimmer-30b": "meta", "poolside/laguna-s-2.1:free": "laguna", "inception/mercury-2.5": "inception",
    "bytedance-seed/seed-1.6-flash": "seed", "bytedance-seed/seed-2-1-turbo": "seed", "gemma-4-31b-it": "gemini",
    "inclusionai/ling-3.0-flash": "ling", "upstage/solar-pro4": UNKNOWN, "amazon/nova-lite-v1": "nova",
    "xiaomi/mimo-v2.5": "mimo", "tencent/hy3": "hunyuan", "mistralai/mistral-large-4-0": "mistral",
    "claude-opus-5-5": "anthropic", "gpt-6-astra": "openai", "gpt-5.3-codex": "openai", "grok-4.7": "grok",
    "glm-5.3": "glm", "deepseek-v4-pro": "deepseek", "minimax-m3": "minimax", "Ultimate": ROUTED,
    "stealth/ox-alpha": UNKNOWN, "mistralai/mistral-nemotron": UNKNOWN,
    "google/gemini-helium": "gemini", "google/gemini-helium-20261218": "gemini", "google/gemini-4-neon": "gemini",
    "amazon/ergo-1.0": "nova", "ergo-1.0": "nova", "amazon/ergo-2-mini": "nova", "amazon/ergo-1.5:free": "nova", "amazon/ergo-1-0": "nova", "AMAZON/ERGO-1.0-max": "nova",
    "amazon/ergo-1.0-20261201": "nova", "amazon/ergo-1.0+x": "nova", "amazon/nova-ergo-1.0": "nova", "google/gemini-helium:free": "gemini", "GOOGLE/GEMINI-HELIUM-MAX": "gemini", "gemini-helium+x": "gemini",
}

def fleet_coverage(root):
    bad = {m: (quorum.model_family(m), f) for m, f in FLEET.items() if quorum.model_family(m) != f}
    assert not bad, f"fleet pins resolve wrongly: {bad}"

def what_a_caller_gets(root):
    assert Op._sha(pathlib.Path(root) / "no-such-file") == "—"
    o = setup(root); o.jobs["w"]["family"] = " STUBA"; assert o.dispatch("v", "x", "b", verifies="w", min_bytes=1)["verifies"] == "w"      # a family is one name in capitals too, in a record as elsewhere
    assert quorum.unresolvable("qwen3-8b") is None and quorum.unresolvable("solar") == quorum.classify("solar")[1] and quorum.unresolvable("auto") is None      # a routed alias is known for what it is
    for m, both in (("swe-2.1", {"swe"}), ("qwen3-8b", set()), ("zephyr-7b", set())): assert type(quorum.also(m)) is frozenset and quorum.also(m) == both, (m, quorum.also(m))
    for argv in ([], ["-m", "swe-2"], ["-m", "swe-2", "-m", "glm-5"], ["-vm=glm-5"]): assert resolve(Harness("r", "Routed Unknown", ["x", *argv], True, True, "free")).family == ROUTED, argv      # called routed, it is that, whatever its pins say
    for v, t, side in ((ROSTER["qoder-ultimate"], "qwen", "verifier"), (ROSTER["qoder"], ROUTED, "target"), (ROSTER["qoder"], ROSTER["qoder-ultimate"], "target"), (ROSTER["qoder-ultimate"], ROUTED, "verifier")):
        try: vet(v, t); raise AssertionError(f"{v.name} verifying {t} allowed")
        except RoutedFamilyError as e: assert f": the {side} is served by a routed alias" in str(e), e

def unresolvable_ids_say_why(root):
    for m, word in (("stealth/ox-alpha", "undisclosed"), ("stealth/claude-opus-5-5", "undisclosed"),
                    ("foo/stealth/claude-opus-5-5", "undisclosed"), ("stealth/nested/ox-alpha", "undisclosed"),
                    ("mistralai/mistral-nemotron", "two lineages"), ("upstage/solar-pro4", "Phi-3"),
                    ("nvidia/qwen3-finetune", "vendor path"), ("thinkingmachines/inkling", "not in"),
                    ("solar", "Phi-3"), ("somehost/solar", "Phi-3"), ("solarx", "not in"), ("solar@x", "not in"), ("swe-21x", "not in"), ("swe-2.1x", "run onto its version")):
        r = resolve(Harness("x", "glm", ["x", "--model", m], True, True, "free"))
        assert r.family == UNKNOWN and word in r.why, (m, r)

def derived_and_joint_ids_are_unknown(root):
    for m in ("mistralai/mistral-nemotron", "nemotron-mistral-1", "nvidia/llama-3.1-nemotron-ultra-253b",
              "qwen3-nemotron-32b", "deepseek-r1-distill-qwen-32b", "deepseek-r1-distill-llama-70b",
              "gemma-claude-x", "gpt-oss-qwen-merge", "nvidia/qwen3-finetune", "google/llama-4-x",
              "nemotron-qwen3-32b", "mistral-llama3-x", "deepseek-r1-distill-qwen2.5-7b", "qwen3-ergo-7b", "ergo-1.0-qwen3-7b"):
        assert quorum.model_family(m) == UNKNOWN, f"{m} resolved {quorum.model_family(m)!r}"
    for m in ("mistralai/mistral-nemo", "mistralai/Mistral-Nemo-Instruct-2407", "mistral-nemo-minitron-8b"):       # Mistral and NVIDIA trained it together
        f, why = quorum.classify(m); assert f == UNKNOWN and "two lineages (mistral and nemotron)" in why, (m, f, why)
    ROSTER["nemo"], ROSTER["super"] = stub("nemo", "mistral", "mistralai/mistral-nemo"), stub("super", "nemotron", "nvidia/nemotron-3-super-120b-a12b")
    for a, b in (("nemo", "super"), ("super", "nemo"), ("nemo", "qoder")): refuses(UnknownFamilyError, lambda: vet(ROSTER[a], ROSTER[b]), f"{a} verifying {b}")
    for m in ("mistralai/mistral-5-flash", "mistralai/mistral-5-nano:free", "Mistral-5-Flash", "mistral-5-0-flash", "mistral-5.1-nano", "mistral-05", "mistral-5", "mistral-medium-5", "mistral-v5-large", "somehost/mistral-5-flash-ft", "mistral-large-4-from-mistral-5", "mistral-5-flash/mistral-large-4", "mistral-5beta", "mistral-small-5bis"):
        f, why = quorum.classify(m); assert f == UNKNOWN and "two lineages (mistral and nemotron)" in why, (m, f, why)      # Mistral 5: pretrained by the two together
    for m in ("nvidia/nemotron-4-super", "nemotron-4", "nemotron-4.5-nano", "nvidia/nemotron-nano-4-12b", "nemotron-4-340b-instruct", "nemotron-04-super"):
        assert quorum.classify(m) == (UNKNOWN, "not in MODEL_FAMILIES"), (m, quorum.classify(m))                                # on a base of NVIDIA's and Mistral's
    for m, fam in (("mistralai/mistral-large-4-0", "mistral"), ("mistral-medium-3-5", "mistral"), ("mistral-small-2506", "mistral"), ("mistral-7b-instruct-v0.5", "mistral"), ("mistral-50-x", "mistral"), ("mistral-small-5b", "mistral"),
                   ("nvidia/nemotron-3-super-120b-a12b", "nemotron"), ("nemotron-3-nano-4b", "nemotron"), ("nemotron-mini-4b-instruct", "nemotron"), ("nemotron-3-super-4-bit", "nemotron"), ("nemotron-3.5-super-vl", "nemotron"), ("mistral-small-5b-instruct", "mistral"), ("mistral-small-5b", "mistral")):
        assert quorum.model_family(m) == fam, (m, quorum.classify(m))
    ROSTER["flash"] = stub("flash", "mistral", "mistralai/mistral-5-flash")
    for a, b in (("flash", "super"), ("super", "flash")): refuses(UnknownFamilyError, lambda: vet(ROSTER[a], ROSTER[b]), f"{a} verifying {b}")

def a_model_on_another_labs_base_is_refused_with_its_base(root):
    """Its name shows the lab that published it alone. Up to v0.3 each of these might check the work of its own base."""
    for base, ids in (("Qwen", ("nvidia/Nemotron-Orchestrator-8B", "nemotron-orchestrator", "nemotron-terminal-32b", "Nemotron-Cascade-8B", "Nemotron-Cascade-8B-Thinking", "nemotron-cascade-14b-thinking", "Nemotron-Research-GooseReason-4B-Instruct", "nvidia/Nemotron-Labs-Agent-Context-Aware-Rerank-4B", "nemotron-labs-audio-visual-flamingo-hf")),
                      ("Mistral's Ministral 3", ("nvidia/Nemotron-3-Embed-8B-BF16", "nvidia/Nemotron-3.5-Embed-1B-NVFP4", "Nemotron-3.5-Rerank-8B-BF16", "nemotron-3-embed", "nemotron-3-rerank:x", "nemotron-3-5-embed-8b")),
                      ("Google's Gemma 3", ("nvidia/Nemotron-3-Content-Safety", "nvidia/Nemotron-3.5-Content-Safety", "nemotron-3-5-content-safety", "nemotron-content-safety-reasoning-4b")),
                      ("Google's Gemma 4", ("nemotron-3.5-bolt:e2b", "nemotron-3.5-bolt:e4b", "nvidia/Nemotron-3.5-Bolt-E4B-4GB", "nemotron-3.5-bolt-q4-e2b", "nemotron_3.5_bolt_e4b", "nemotron-3.5-bolt@e2b", "nemotron-3.5-bolt+e4b", "nemotron-3-5-bolt-e4b")),
                      ("Qwen 2.5", ("moonshotai/Kimi-Dev-72B", "kimi-dev", "kimi_dev:free", "kimi-dev+x", "kimi-dev[1m]", "kimi-dev@x", "kimi-dev.2", "kimi-dev2", "kimi-dev72b", "kimi-devthinking", "moonshotai/Kimi-Audio-7B-Instruct", "kimi-audio")),
                      ("Qwen", ("MiniMaxAI/MiniMax-H3", "minimax-h3:free", "MiniMax-H3-Image", "minimax-h3-image-pe-fp4", "MiniMax-Music3", "Comfy-Org/MiniMax-Music-3", "minimax_music_3[1m]", "minimax-h-3", "minimax_music_3thinking:free", "minimax-music-31124", "minimax-h3x")),
                      ("Qwen 3.5 (MiMo-V2.6-Distill-Qwen-9B, which Ollama calls mimo-v2.6; Xiaomi's own have another word there, mimo-v2.6-pro)", ("mimo-v2.6", "mimo-v2.6:9b", "MiMo-V2.6:latest", "ollama/mimo-v2.6", "xiaomi/mimo-v2.6", "mimo-v2.6@x", "mimo-v2.6[1m]",
                                                                               "mimo-v2-6", "MiMo-V2.6-9B-MLX-4bit", "mimo-9b", "mimo_9b", "mimo-v2.5:9b", "mimo-some-coder-9b-gguf", "mimo-v2.6.9b", "mimo-v2.6-9b1124", "mimo-9binstruct", "mimo-v2.6-distill", "mimo-distilled", "mimo-v2.6-pro-distil")),
                      ("Qwen or Llama (as every R1 whose size is not 671B)", ("deepseek-r1:1.5b", "deepseek-r1:7b", "deepseek-r1:8b", "deepseek-r1:14b", "deepseek-r1:32b", "deepseek-r1:70b", "ollama/deepseek-r1:8b", "DeepSeek-R1-70B", "deepseek/deepseek-r1:8b", "deepseek-r1:32b-fp16", "deepseek-r1-medical-14b-gguf",
                                                                               "deepseek-r1+8b", "deepseek_r1_8b", "deepseek-r1@8b", "deepseek-r1(8b)", "deepseek-r1-0528-8b", "deepseek-r1:671b-to-8b", "deepseek-r1:16b", "deepseek-r1:61b", "deepseek-r1:672b", "deepseek-r1:1671b", "deepseek-r1:0.671b", "deepseek-r1.32b", "deepseek/deepseek-r1.5b", "deepseek-r1:671b-37b2", "deepseek-r1:8binstruct")),
                      ("Qwen or Llama (as are all of DeepSeek's distills, and all it has of 1.5, 8, 14, 32 or 70B)", ("deepseek-r1-distill", "deepseek/deepseek-r1-distill", "deepseek-distill-7b", "deepseek-r1-0528-distilled", "deepseek_1.5B_gguf", "deepseek-8b", "deepseek-coder-8b", "deepseek-coder.8b", "deepseek-v4-8b2", "deepseek-coder-8bpreview", "deepseek-14b-chat", "deepseek-32b", "deepseek-70b", "deepseek-v3:70b", "deepseek-r10-8b")),
                      ("Qwen 2 (its encoder)", ("deepseek-ai/DeepSeek-OCR-2", "deepseek-ocr2", "deepseek-ocr-2-8bit", "deepseek-ocr2x", "deepseek-ocr-21124", "deepseek/deepseek-ocr-2:free")),
                      ("Qwen 3 (Ollama's name for an R1 of 8B; for DeepSeek's own write deepseek/deepseek-r1)", ("deepseek-r1", "DeepSeek-R1:latest", "ollama/deepseek-r1", "somehost/deepseek-r1:latest", "xiaomi-x/deepseek-r1", "deepseek-r1:cloud", "deepseek-r1@x", "deepseek-r1[1m]"))):
        for m in ids: assert quorum.classify(m) == (UNKNOWN, f"built on {base}, so it is two labs' though its name shows one. quorum v0.3 took it for one lab's: see BASES.md") and quorum.also(m) == set(), (m, quorum.classify(m))
    for m, fam in (("kimi-k2.6", "k3"), ("minimax-m3", "minimax"), ("minimax-music-2.5", "minimax"), ("minimax-h2", "minimax"), ("mimo-v2.6-pro", "mimo"), ("mimo-v2-6-pro", "mimo"), ("mimo-7b-rl", "mimo"), ("mimo-19b", "mimo"), ("mimo-7b-a9b", "mimo"), ("mimo-7b-9bit", "mimo"), ("mimo-v2.60", "mimo"), ("mimo-v2.5", "mimo"), ("mimo-v206", "mimo"), ("mimo-v2.6.1", "mimo"), ("mimo-v2.6b", "mimo"), ("xiaomi/mimo-v2.6-flash:free", "mimo"), ("XiaomiMiMo/MiMo-V2.6-Pro-RL", "mimo"),
                   ("deepseek/deepseek-r1", "deepseek"), ("deepseek-ai/DeepSeek-R1", "deepseek"), ("openrouter/deepseek/deepseek-r1", "deepseek"), ("deepseek/deepseek-r1:latest", "deepseek"), ("deepseek/deepseek-r1:free", "deepseek"), ("deepseek-r1-0528", "deepseek"), ("deepseek-r1-base", "deepseek"), ("deepseek-r1x-7b", "deepseek"), ("deepseek-r1-zero", "deepseek"), ("deepseek-r1:671b", "deepseek"), ("deepseek-r1:685b", "deepseek"),
                   ("deepseek-r1:671b-0528-q4_K_M", "deepseek"), ("deepseek-r1-685b", "deepseek"), ("deepseek-r1:671b-4bit", "deepseek"), ("deepseek-r10", "deepseek"), ("deepseek-r10-9b", "deepseek"), ("deepseek-r1.5", "deepseek"), ("deepseek-r1t2-chimera", "deepseek"), ("deepseek/deepseek-r1:cloud", "deepseek"),
                   ("deepseek-coder-1.3b-base", "deepseek"), ("deepseek-coder-6.7b-instruct", "deepseek"), ("deepseek-llm-7b-chat", "deepseek"), ("deepseek-moe-16b", "deepseek"), ("deepseek-coder-33b", "deepseek"), ("deepseek-llm-67b", "deepseek"), ("deepseek-v4-18b", "deepseek"), ("deepseek-v4-a8b", "deepseek"), ("deepseek-v4-8bit", "deepseek"), ("deepseek-v4-105b", "deepseek"),
                   ("deepseek-ocr", "deepseek"), ("deepseek-ocr-3", "deepseek"), ("deepseek-ai/deepseek-v3-gptq-int4", "deepseek"), ("Qwen/Qwen3-30B-A3B-GPTQ-Int4", "qwen"), ("qwen3-8b-gptqmodel-4bit", "qwen")):
        assert quorum.classify(m) == (fam, "pinned"), (m, quorum.classify(m))
    for m, word in (("deepseek-r1-distill-qwen-32b", "two lineages (deepseek and qwen)"), ("qwen/deepseek-r1:8b", "two lineages (deepseek and qwen)"), ("bytedance/deepseek-r1:8b", "vendor path bytedance is seed"), ("bytedance/kimi-dev-72b", "vendor path bytedance is seed")):
        f, why = quorum.classify(m); assert f == UNKNOWN and word in why, (m, f, why)                                 # a name that says it, says it first
    ROSTER["orch"], ROSTER["r1"], ROSTER["dev"] = stub("orch", "nemotron", "nvidia/nemotron-orchestrator-8b"), stub("r1", "deepseek", "ollama/deepseek-r1:14b"), stub("dev", "k3", "moonshotai/kimi-dev-72b")
    for n in ("orch", "r1", "dev"):                                                                                   # its own base's work, and every other's
        for other in ("qoder", "agy"): refuses(UnknownFamilyError, lambda: vet(ROSTER[n], ROSTER[other]), f"{n} verifying {other}"); refuses(UnknownFamilyError, lambda: vet(ROSTER[other], ROSTER[n]), f"{other} verifying {n}")

def nvidias_entry_is_a_list(root):
    """Under one name it publishes its own models and other labs'. Only the lines that its cards say it trained are its own; no other is guessed at."""
    for m in ("nemotron", "nemotron-3", "nemotron-3-superb", "nemotron-3.5-nano", "nemotron-3.5-ultra", "nemotron-nano-9b", "nemotron-nano-9b-v21", "nemotron-nano-8b-v2", "nemotron-cascade-20b", "nemotron-cascade-3", "nemotron-mini", "nemotron-mini-8b", "nemotron-h-56b", "nemotron-terminal2", "nemotron-cascade-8bis", "nemotron-3-embedded", "nemotron-3-embed2", "nemotron-content-safetynet", "nemotron-content-safety4", "nemotron-3-8b-base-4k", "nemotron-40-x", "nemotron-315-super", "nemotron-5-ultra",
              "nemotron-70b-instruct", "nvidia/nemotron-super-49b-v1", "nemotron-ultra-253b", "nemotron-nano-8b-v1", "nemotron-nano-4b-v1.1", "nvidia/NVIDIA-Nemotron-3-Super-120B-A12B-BF16"):      # five of these are on Llama, by their full names
        assert quorum.classify(m) == (UNKNOWN, "not in MODEL_FAMILIES"), (m, quorum.classify(m))
    for m in ("nvidia/nemotron-3-nano-30b-a3b", "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free", "nemotron-3-super", "nemotron-3-ultra+x", "nvidia/nemotron-3-ultra-550b-a55b:free", "nemotron-3.5-lightning", "nemotron-3-5-lightning", "nemotron_3_5_bolt_74b", "nvidia/nemotron-3.5-super-vl:free", "nemotron-3.5-bolt", "nemotron-3.5-bolt:latest", "nvidia/nemotron-3.5-bolt-74b-a9b", "nemotron-3.5-bolt-release4", "nemotron-3.5-bolt-74e2",
              "nvidia/nemotron-nano-9b-v2:free", "nvidia/nemotron-nano-12b-v2-vl", "nemotron-cascade-2", "nemotron-cascade-2-30b-a3b", "nemotron-mini-4b"):
        assert quorum.classify(m) == ("nemotron", "pinned"), (m, quorum.classify(m))

def the_page_of_bases_and_the_code_agree(root):
    """BASES.md is the evidence and the code the rule: neither has a name that the other lacks. And what the page says of v0.3 is what the refusal says."""
    page = (pathlib.Path(quorum.__file__).parent / "BASES.md").read_text(); refused, own = page.split("## NVIDIA's own lines"); own = own.split("## How they were found")[0]
    rows = [(re.findall(r"`([^`]+)`", l.split("|")[1]), l) for l in refused.splitlines() if l.startswith("| `")]; names = [n for ns, _ in rows for n in ns]
    assert len(rows) >= 36 and len(names) == len(set(names)) and all("26 December 2026" in l or "/blob/" in l for _, l in rows), len(rows)
    for ns, l in rows:
        for n in ns: f, why = quorum.classify(n); assert f == UNKNOWN and why.startswith("built on "), (n, why)
        assert l.rstrip(" |").split("| ")[-1].strip() in {f for _, f in MODEL_FAMILIES}, l                                             # v0.3 took it for one lab's
    short = re.findall(r"`([^`]+)`", page.split("Uploads shorten them too")[1].split("\n\n")[0]); assert len(short) >= 4 and all(quorum.classify(n)[1].startswith("built on ") for n in short), short
    tail = lambda n: quorum.norm(n.split("/")[-1])
    for pat, base, _ in quorum.ON_ANOTHERS_BASE: assert any(re.match(pat, tail(n)) for n in names), f"{pat}: no line on the page"
    mine = [re.findall(r"`([^`]+)`", l.split("|")[1])[0] for l in own.splitlines() if l.startswith("| `")]
    assert len(mine) >= 13 and all(quorum.classify(n) == ("nemotron", "pinned") for n in mine), mine
    for one in ("3-nano", "3-super", "3-ultra", "3.5-super", "3.5-lightning", "3.5-bolt", "nano-9b-v2", "nano-12b-v2", "cascade-2", "mini-4b"): assert any(n.startswith("nemotron-" + one) for n in mine), one
    assert not re.search(r"[^\x00-\x7f]", re.sub(r"(?m)^\|.*$", "", page).replace("…", "")), "an odd sign in the page's own text"

def ollama_is_a_host_and_no_llama(root):
    for m, fam in (("ollama/qwen3:8b", "qwen"), ("ollama_chat/deepseek-v3.1", "deepseek"), ("OLLAMA/kimi-k2.6:cloud", "k3"), ("ollama/llama-3.1-8b", "meta"), ("qwen3-8b-ollama", "qwen")):
        assert quorum.classify(m) == (fam, "pinned"), (m, quorum.classify(m))
    for m in ("ollama/qwen3-llama-merge", "qwen3-codellama", "qwen3-xllama", "qwen3-prollama", "ollama-llama/qwen3-8b", "llama/qwen3-8b", "llamacpp/qwen3-8b"):
        f, why = quorum.classify(m); assert f == UNKNOWN and "two lineages (qwen and meta)" in why, (m, f, why)

def another_labs_model_as_any_value_makes_the_pin_unknown(root):
    """Whatever the option is called: --advisor stands here for every one that nobody has thought of."""
    def of(*more, pin="gpt-5", fam="openai"): return resolve(Harness("o", fam, ["codex", "-m", pin, *more], True, True, "free"))
    for more in (["--advisor", "kimi-k3"], ["--advisor=kimi-k3"], ["--editor=openrouter/moonshotai/kimi-k3"], ["-o", "model", "kimi-k3"], ["--route", "moonshotai/kimi-k3:free,openai/gpt-5"], ["-d", "temp=0&model=kimi-k3"], ["--config", "a.planner:kimi-k3"], ["--config", "a:b:kimi-k3"],
                 ["-c", 'migrations={"gpt-5"="kimi-k3"}'], ["-c", 'plan=["gpt-5","kimi-k3"]'], ["-c", "plan=[gpt-5|kimi-k3]"], ["-c", "a=(kimi-k3)"], ["-c", "a='kimi-k3'"], ["-c", "a;kimi-k3"], ["kimi-k3"], ["--planner", "opus"], ["--planner", "Qwen3.8-Max"], ["--planner", "KIMI-K3"], ["--a", "x", "--b", "k3"], ["--b", "swe-2.1"],
                 ["--advisor", "kimi_k3"], ["--advisor=Kimi_K3"], ["--advisor", "glm_5.3"], ["-akimi_k3"], ["--advisor", "qwen3_8b"], ["--advisor", "KIMI_k3"], ["--advisor", "kimi-k3.latest"], ["--advisor", "kimi-k3.x"], ["--advisor", "KIMI_K3-turbo"], ["--advisor", "moonshot.ai/kimi-k3"], ["--advisor", "KIMI_"], ["--advisor=kimi-k3.turbo1"],
                 ["-akimi-k3"], ["-aqwen3.8"], ["-Aqwen3.8"], ["-1qwen3.8"], ["-vaqwen3.8"], ["-xvaqwen3.8"], ["-wxvaqwen3.8"], ["-aopenrouter/moonshotai/kimi-k3"], ["-agpt-5,kimi-k3"], ["-ax:kimi-k3"], ["-a=kimi-k3"], ["-d", "a&kimi-k3"], ["-c", "{kimi-k3}"], ["-c", "[kimi-k3"], ["-c", "[swe-2.1]"], ["-c", "(swe-2.1)"]):
        r = of(*more); assert r.family == UNKNOWN and "several models" in r.why and "<unparsed" in r.why, (more, r)
    for more in (["--advisor", "gpt-5.1"], ["--advisor", "some-model"], ["--permission", "auto"], ["--seed", "42"], ["--sampling", "0.7"], ["--key-env", "KIMI_API_KEY"], ["--key-env=KIMI_API_KEY"], ["--dir", "/data/kimi-k3"], ["--dir", "./kimi-k3"], ["--dir=../kimi-k3"], ["--dir", "~/kimi-k3"], ["--notes", "kimi-k3.md"],
                 ["--notes=runs/kimi-k3-answer.json"], ["--notes", "kimi-k3.MD"], ["--notes", "kimi-k3.ipynb"], ["--key", "KIMI_K3"], ["--key", "HY3_KEY"], ["--key", "SWE_2_KEY"], ["--sound", "kimi-k3.mp3"], ["--url", "https://host/v1"], ["-p", "compare with kimi-k3"], ["-p", "kimi-k3\nand"], ["-p", "{prompt}"], ["--kimi-k3"], ["--provider", "deepseek"], ["--reviewer", "codex"], ["", "=", ":", ",,"],
                 ["-agpt-5.1"], ["-asome-word"], ["-C/data/kimi-k3"], ["-C./kimi-k3"], ["-C../kimi-k3"], ["-C~/kimi-k3"], ["-oqwen3.md"], ["-oqwen3.json"], ["--notes", "kimi-k3.json"], ["-p", "-aqwen3 is no option here"], ["-ab"], ["-a"], ["-"]):
        r = of(*more); assert r.family == "openai", (more, r)
    assert of("--advisor", "kimi-k3.5").family == UNKNOWN == of("--advisor", "qwen3.8").family                         # a version is no file's ending
    for value, pin, fam, got in (("swe-2", "swe-2.1", "k3", "k3"), ("kimi-k3", "swe-2.1", "swe", "k3"), ("swe-2.1", "swe-2", "swe", UNKNOWN), ("swe-2.1", "kimi-k3", "k3", UNKNOWN), ("qwen3.8", "swe-2.1", "k3", UNKNOWN)):      # SWE-2.1's two labs, both ways
        r = of("--advisor", value, pin=pin, fam=fam); assert r.family == got, (value, pin, r)
    r = resolve(Harness("o", "openai", ["kimi-k3", "-m", "gpt-5"], True, True, "free")); assert r.family == "openai", r           # the program's own name
    qwen = lambda *argv: resolve(Harness("o", "qwen", [*argv, "-m", "Qwen3.8-Max"], True, True, "free")).family                    # codex is a program too; codex/gpt-5.3 is none
    assert qwen("npx", "codex") == qwen("env", "A=1", "codex", "exec") == "qwen" and qwen("x", "--advisor", "codex/gpt-5.3") == UNKNOWN
    r = resolve(Harness("o", "openai", ["x", "run", "qwen3:8b"], True, True, "free")); assert r.family == UNKNOWN and "several models" not in r.why, r
    for flag in ("--model=", "-m="): assert quorum.pinned_models(["x", f"{flag}a=qwen3-8b"]) == ["a=qwen3-8b"] and resolve(Harness("o", "qwen", ["x", f"{flag}a=qwen3-8b"], True, True, "free")).family == UNKNOWN      # all after the first sign
    assert quorum.pinned_models(["x", "-m", "gpt-5", "--advisor", "kimi-k3"]) == ["gpt-5", "<unparsed 'kimi-k3'>"] and quorum.pinned_models(["x", "--advisor", "kimi-k3"]) == []

def swe_2_1_counts_with_two_labs(root):
    for m in ("swe-2.1", "swe-2-1", "SWE-2.1", "swe-2-1-max", "swe-2.1-max", "swe-2.1-high", "cognition/swe-2.1", "swe-2-1-20261124", "swe-2.1:free", "swe-2.1+x",
              "swe-2.1.0", "swe-2-1-0", "swe-2-1-0-max", "swe-2.1-32b", "swe-2-1-8b-high", "swe-2-1-2026-11-24", "swe-2-1-1124", "swe-2-1-11-24", "swe-2.1.3", "swe-2-1-3", "swe-2_1_3-max", "swe-2-_1", "swe-2-.1-max", "swe-02.1", "swe-2-01-max", "swe-2.01", "swe-2.-1", "swe-2.1-swe-bench", "swe-2.1-kimi", "moonshotai/swe-2.1", "swe-2.1.0x", "swe-2.1.", "swe-2-1.max"):
        assert quorum.classify(m) == ("k3", "pinned") and quorum.also(m) == {"swe"}, (m, quorum.classify(m), quorum.also(m))
    for m in ("kimi-code/k3", "swe-2", "swe-1-7", "swe-2.12", "gpt-6-astra", "x/y"):
        assert quorum.also(m) == set(), (m, quorum.also(m))
    for m in ("swe-2.1x", "swe-2-1x", "swe-2.1qwen", "swe-2-1qwen3-max", "SWE-2_1m", "cognition/swe-2.1foo:free", "swe-2.1@qwen", "swe-2-1@x", "swe-2-_1x",
              "swe-2.1(qwen", "swe-02.1x", "swe-2.01x", "swe-2.1(preview)", "swe-2.1[1m]", "swe-2.1~"):
        f, why = quorum.classify(m); assert f == UNKNOWN and "something run onto its version" in why, (m, f, why)
    for m in ("swe-2.1x", "stealth/swe-2.1", "openai/swe-2.1", "swe-2.1-qwen3"):                                       # no family, no second lab
        assert quorum.model_family(m) == UNKNOWN and quorum.also(m) == set(), (m, quorum.classify(m), quorum.also(m))

def a_lab_named_anywhere_is_seen(root):
    for m, two in (("amazon/ergo-1-0qwen", "nova and qwen"), ("gpt-5-1qwen", "openai and qwen"), ("glm-5-2claude3", "glm and anthropic"), ("deepseek-r1-0llama", "deepseek and meta"), ("swe-2-1-3qwen", "k3 and qwen"),
                   ("gpt-5-10qwen", "openai and qwen"), ("gpt-5-1qwen3", "openai and qwen"), ("gpt-5-1k3", "openai and k3"), ("swe-2-10k3", "swe and k3"), ("deepseek-r1qwen", "deepseek and qwen"),
                   ("gpt-5-v1qwen", "openai and qwen"), ("gpt-5-1@qwen", "openai and qwen"), ("qwen3-8b(llama)", "qwen and meta"), ("glm-5-[kimi]", "glm and k3"), ("mistral-large-4xqwen", "mistral and qwen"), ("gpt-6-12xllama3", "openai and meta"), ("minimax-m2k3max", "minimax and k3"), ("glm-5-k3thinking", "glm and k3"), ("deepseek-r1-32bqwen", "deepseek and qwen"), ("gpt-5-70bllama3", "openai and meta"),
                   ("gpt-5-4bitqwen", "openai and qwen"), ("deepseek-r1-16gbqwen", "deepseek and qwen"), ("swe-2.1.0maxqwen", "k3 and qwen"), ("GPT-5-MaxKimi", "openai and k3"), ("glm-5-kimiko", "glm and k3"), ("gpt-5-seedling", "openai and ling, seed"), ("qwen3-multilingual", "qwen and ling"), ("gpt-5-maxk3", "openai and k3"),
                   ("qwen3-8b-o3-distill", "qwen and openai"), ("qwen3-gptqgpt", "qwen and openai"), ("qwen3-gpt", "qwen and openai"), ("llama-4-o1", "meta and openai"), ("deepseek-r1@o4-mini", "deepseek and openai"), ("o3/glm-5", "glm and openai"), ("qwen3-ministral-8b", "qwen and mistral"),
                   ("gpt-5-devstral", "openai and mistral"), ("glm-5-mycodestral2", "glm and mistral"), ("qwen3-magistral", "qwen and mistral"), ("gemma-4-pixtral", "gemini and mistral"), ("gpt-5-voxtral", "openai and mistral"),
                   ("qwen3-o3mini", "qwen and openai"), ("llama-4-o4mini-high", "meta and openai"), ("qwen3-o1preview", "qwen and openai"), ("qwen3-o3x", "qwen and openai"),
                   ("qwen3-mathstral-7b", "qwen and mistral"), ("gpt-5-k2.5", "openai and k3"), ("qwen3-moonlight-16b", "qwen and k3"), ("gpt-5-tongyi", "openai and qwen"), ("tongyi/gpt-5", "openai and qwen"), ("qwen3-codegeex-4", "qwen and glm"),
                   ("qwen3-abab6.5", "qwen and minimax"), ("qwen3-learnlm-2", "qwen and gemini"), ("qwen3-lyria-4", "qwen and gemini"), ("qwen3-titan-text", "qwen and nova"), ("qwen3-ui-tars-7b", "qwen and seed"), ("qwen3-UI.TARS-7b", "qwen and seed"), ("qwen3-wizardlm-8b", "qwen and microsoft"), ("llama-3-bitnet", "meta and microsoft"), ("qwen3-cosmos-7b", "qwen and nemotron"), ("qwen3-bagel-7b", "qwen and seed"), ("qwen3-imagen-4", "qwen and gemini"), ("qwen3-veo-3", "qwen and gemini"), ("qwen3-veo3", "qwen and gemini"), ("qwen3-hy.mt2-7b", "qwen and hunyuan"),
                   ("qwen3-hy-mt2-7b", "qwen and hunyuan"), ("qwen3-uitars-7b", "qwen and seed"), ("qwen3-32bui-tars", "qwen and seed"), ("qwen3-2uitars", "qwen and seed"), ("qwen3-ring-2.6-1t", "qwen and ling"), ("gpt-5-ring", "openai and ling"), ("qwen3-Ming-lite", "qwen and ling"), ("ring/glm-5", "glm and ling"), ("qwen3-2ring", "qwen and ling"),
                   ("qwen3-2o3", "qwen and openai"), ("qwen3-1o3mini", "qwen and openai"), ("qwen3-nemoguard-8b", "qwen and nemotron"),
                   ("glm-5-qvq", "glm and qwen"), ("llama-3.1-minitron-4b", "meta and nemotron"), ("qwen3-cogvlm2-19b", "qwen and glm"), ("qwen3-cogagent-9b", "qwen and glm"), ("nova-whisper-hinglish", "nova and openai"), ("gemma-4-sora", "gemini and openai"), ("gemma-4-sora2-hd", "gemini and openai"),
                   ("mistral5/mistral-large", "mistral and nemotron"), ("qwen3-8b-swe-2.1", "qwen and k3, swe"), ("kimi-code/swe-2", "swe and k3"), ("kimi-code/qwen3-72b", "qwen and k3"), ("qwen3/gpt-5", "openai and qwen"), ("somehost/My-Qwen/glm-5:free", "glm and qwen"), ("swe-agent/claude-opus-5", "anthropic and swe"), ("openrouter/x.gemini/llama-4", "meta and gemini")):
        f, why = quorum.classify(m); assert f == UNKNOWN and two in why, (m, f, why)
    for m, fam in (("gpt-6-1m", "openai"), ("glm-4-5v", "glm"), ("gemma-4-26b-a4b-it", "gemini"), ("qwen3-4b", "qwen"), ("swe-2-1-32b", "k3"), ("claude-opus-5-6[1m]", "anthropic"), ("glm-5-k32", "glm"), ("glm-5-k30-max", "glm"),
                   ("kimi-code/k3", "k3"), ("kimi-code/swe-2.1", "k3"), ("swe-host/kimi-code/swe-2.1", "k3"), ("somehost/gpt-5", "openai"), ("deepseek-ai/deepseek-v4", "deepseek"), ("google/diffusiongemma-26b", "gemini"), ("k30-host/gpt-5", "openai"),
                   ("glm-5-turbo1", "glm"), ("nova-pro1", "nova"), ("qwen3-o12", "qwen"), ("qwen3-k21", "qwen"), ("qwen3-turbo3", "qwen"), ("qwen3-o2", "qwen"), ("qwen3-string", "qwen"), ("qwen3-streaming", "qwen"), ("qwen3-rings", "qwen"), ("qwen3-guitars", "qwen"), ("qwen3-rveo", "qwen"), ("qwen3-veoh", "qwen"), ("gemma-4-kurdish-sorani", "gemini"), ("gpt-5-whisper", "openai"), ("glm-5-cogvlm", "glm"), ("gpt-5-o3", "openai"), ("mistral-devstral-2", "mistral")):
        assert quorum.model_family(m) == fam, (m, quorum.classify(m))

def two_pins_that_only_fold_alike_are_two(root):
    for a, b in (("qwen3-\u00df", "qwen3-ss"), ("\u017fwe-2.1", "swe-2.1")):
        for pins in ((a, b), (b, a)):
            r = resolve(Harness("x", quorum.classify(b)[0], ["x", "-m", pins[0], "-m", pins[1]], True, True, "free")); assert r.family == UNKNOWN and "several models" in r.why, (pins, r)
        r = resolve(Harness("x", quorum.classify(b)[0], ["x", "-m", a, "-m", a], True, True, "free")); assert r.family == UNKNOWN and "outside ASCII" in r.why, (a, r)
    r = resolve(Harness("x", "qwen", ["x", "-m", "Qwen3_8b", "-m", "qwen3-8b"], True, True, "free")); assert (r.family, r.model) == ("qwen", "qwen3-8b"), r      # capitals and "_" are no other model, and the last is the one that counts
    r = resolve(Harness("x", "qwen", ["x", "-vm", "zephyr-7b"], True, True, "free")); assert (r.family, r.model) == (UNKNOWN, "<unparsed '-vm'>") and r.why.startswith("argv pins several models"), r

def swe_2_1_named_elsewhere_names_kimi(root):
    for m in ("swe-2.1/swe-2", "SWE-02_01-max/swe-2:free", "somehost/my-swe-2-1/swe-1.7", "swe-2-from-swe-2.1", "swe-3+swe-2-1-3",
              "swe.2.1/swe-2", "swe2.1/swe-2", "swe--2.1/swe-2", "SWE 2.1/swe-2", "swe2-1-max/swe-2:free", "swe-2-from-swe.2.1", "swe.02.01/swe-1.7", "swe-2 . 1/swe-2", "swe/2.1/swe-2", "swe-2:1/swe-3", "swe-v2.1/swe-2", "swe-2-from-swe-v2.1", "swe-version-02.1/swe-1.7", "sweV2-1/swe-2", "swe-2-2.1/swe-2", "swe-v2-2.1/swe-2", "swe-1.7-2.1/swe-2", "swe-2-and-2.1/swe-2", "swe-2-2.1", "swe-1.7-to-2.1", "swe-12-2.1/swe-2", "swe-2026-2.1", "swe-1234-2.1", "swe-2-2026-02.01", "swe-2-2026-2-01", "swe-2-2026-02-1", "swe-2026-02-010-2.1", "swe-2-226-02-01",
              "swe-2+1/swe-2", "swe-2 1/swe-2", "swe-2@1/swe-2", "swe-2(1)/swe-2", "swe-2~1/swe-2", "swe-2[1]/swe-2", "swe-1-2-1", "swe-1_2_1", "swe-1-02-01-max"):      # the last three are 1.2.1 or 2.1, and nobody can say which
        f, why = quorum.classify(m); assert f == UNKNOWN and "two lineages (swe and k3)" in why, (m, f, why)
    for m, fam in (("swe-2.1/swe-2.1-max", "k3"), ("swe-2.12/swe-2", "swe"), ("swe-2/swe-2.12", "swe"), ("swe2.1/swe-2.1", "k3"), ("swe2.12/swe-2", "swe"), ("swe21/swe-2", "swe"), ("swe2/swe-1.7", "swe"), ("swe-12.1/swe-2", "swe"), ("swe-v12.1/swe-2", "swe"), ("swe-v2.12/swe-2", "swe"), ("swe-1.7-2.12", "swe"), ("swe-1.7-12.1", "swe"), ("swe-2-128k", "swe"), ("swe-3-2027-02-01", "swe"), ("swe-2-2026-02-01-max", "swe"), ("swe-2026-02-01", "swe"), ("swe-2026.02.1", "swe"), ("swe-3-max-2027.02.01", "swe")):
        assert quorum.classify(m) == (fam, "pinned"), (m, quorum.classify(m))

def an_id_outside_ascii_is_unknown(root):
    for m in ("swe-2.1\u03b2", "swe-\uff12.\uff11", "swe-\u0662.\u0661-max", "gpt-5-\u0431", "qwen3\u20118b", "c\u043egnition/swe-2.1", "\uff47pt-5",
              "gpt-5-qwen\u00df", "gpt-5-qwen\ufb01", "swe-2.1-\u00dfqwen", "\u017fwe-2.1", "\u212a3", "swe-2\u00a01", "swe-2.1\u00a0", "c\u043egnition/auto"):
        f, why = quorum.classify(m); assert f == UNKNOWN and "outside ASCII" in why and quorum.also(m) == set(), (m, f, why)

def an_id_holds_no_sign_that_no_id_has(root):
    """A harness's {prompt} is filled in wherever it stands, so in a pin the prompt would name the model. A shell reads $NAME, a parser \\u0071."""
    odd = [c for c in map(chr, range(128)) if not c.isalnum() and c not in " \t\n\r\f\v_./:+@~[]()-"]; assert len(odd) == 48, len(odd)
    for m, c in [(f"gpt-5{c}", c) for c in odd] + [(f"{c}gpt-5", c) for c in odd] + [(f"some{c}host/gpt-5", c) for c in odd] + [(f"gpt-5-q{c}wen", c) for c in odd] + [("qwen3-{prompt}", "{"), ("qwen3-8b/{prompt}", "{"), ("swe-2.1\x1b", "\x1b"), ("auto\0", "\0"), ("gpt-5-%71wen", "%"), ("swe-2.1,qwen", ","), ("swe-2.1?", "?"), ("gpt-5-\\u0071wen", "\\"), ("qwen3-$SIZE", "$")]:
        f, why = quorum.classify(m); assert f == UNKNOWN and why.startswith(f"{c!r} is no sign that a model's id has") and quorum.also(m) == set(), (m, f, why)
    for thing in (None, 5, 5.1, True, b"gpt-5", ["gpt-5"], ("gpt-5",), {"model": "gpt-5"}, {"gpt-5"}, [], {}): assert quorum.model_family(thing) == UNKNOWN and quorum.also(thing) == set() and quorum.unresolvable(thing), thing
    r = resolve(Harness("x", "qwen", ["x", "--model", "qwen3-{prompt}", "{prompt}"], True, True, "free")); assert r.family == UNKNOWN and "'{' is no sign" in r.why, r
    for m, fam in ((" gpt-5\t", "openai"), ("gpt-5\r\n", "openai"), ("claude-opus-5-6[1m]", "anthropic"), ("~google/gemini-4-neon", "gemini"), ("Kimi K3 (preview)", "k3"), ("gpt-5+x@2026", "openai"), ("gpt_5_x:free", "openai"), ("some@host/gpt-5.1", "openai")):
        assert quorum.model_family(m) == fam, (m, quorum.classify(m))

def cognition_is_a_vendor_that_must_agree(root):
    for m in ("cognition/qwen3-72b", "cognition/gpt-6-astra", "Cognition/kimi-k3:free"):
        f, why = quorum.classify(m); assert f == UNKNOWN and "vendor path cognition is swe" in why, (m, f, why)
    for m, says in (("z.ai/qwen3-8b", "vendor path z.ai is glm"), ("X.AI/gpt-5", "vendor path x.ai is grok"), ("somehost/z.ai/kimi-k3", "vendor path somehost/z.ai is glm"),
                    ("moonshot/swe-2-max", "vendor path moonshot is k3"), ("zai/qwen3-8b", "vendor path zai is glm"), ("xai/gpt-5", "vendor path xai is grok"), ("xai-org/qwen3-8b", "vendor path xai-org is grok"),
                    ("~google/claude-opus-latest", "vendor path ~google is gemini"), ("~x.ai/qwen3-8b", "vendor path ~x.ai is grok")):
        f, why = quorum.classify(m); assert f == UNKNOWN and says in why, (m, f, why)
    assert quorum.classify("z.ai/glm-5.3") == ("glm", "pinned") == quorum.classify("z_ai/glm-5.3") == quorum.classify("zai/glm-5.3")
    assert [quorum.model_family(m) for m in ("moonshot/kimi-k3", "xai/grok-4.7", "xai-org/grok-2", "~google/gemini-helium-latest", "~moonshotai/kimi-latest")] == ["k3", "grok", "grok", "gemini", "k3"]
    for m, fam in (("cognition/swe-2.1", "k3"), ("cognition/swe-2-1-max:free", "k3"), ("cognition/swe-2", "swe"), ("Cognition/SWE-1.7", "swe")):
        assert quorum.classify(m) == (fam, "pinned"), (m, quorum.classify(m))
    f, why = quorum.classify("openai/swe-2.1"); assert f == UNKNOWN and "vendor path openai is openai; the model line is k3" in why, (f, why)

def a_firm_is_known_by_its_letters_and_digits(root):
    """Up to v0.3 a space or a dot beside a slash, or another sign in a firm's name, hid the firm."""
    for sign in (" ", "_", ".", "-", "~", "~ ", "--", "+", ":", "(", ")", "@", "\t", "._"):
        for firm, fam in (("cognition", "swe"), ("google", "gemini"), ("nvidia", "nemotron"), ("OpenAI", "openai"), ("tencent", "hunyuan"), ("z-ai", "glm"), ("x-ai", "grok"), ("moonshotai", "k3"), ("meta-llama", "meta")):
            for path in (sign + firm, firm + sign, sign + firm + sign, f"somehost/{sign}{firm}", f"{firm}{sign}/somehost"):
                f, why = quorum.classify(path + "/claude-opus-5-6"); assert f == UNKNOWN and (f"is {fam}; the model line is anthropic" in why or "two lineages" in why), (path, f, why)
        for path in (sign + "stealth", "Stealth" + sign, f"openrouter/{sign}stealth{sign}", f"stealth{sign}/openai"):
            f, why = quorum.classify(path + "/gpt-5"); assert f == UNKNOWN and "undisclosed" in why, (path, f, why)
    for firm, fam, model in (("z.ai", "glm", "glm-5.3"), ("z..ai", "glm", "glm-5.3"), ("Z AI", "glm", "glm-5.3"), ("z_ai", "glm", "glm-5.3"), ("zai.org", "glm", "glm-5.3"), ("ZhipuAI", "glm", "glm-5.3"), ("zhipu.ai", "glm", "glm-5.3"),
                             ("x.ai", "grok", "grok-4.7"), ("xai", "grok", "grok-4.7"), ("xai_org", "grok", "grok-4.7"), ("moonshot.ai", "k3", "kimi-k3"), ("moonshot-ai", "k3", "kimi-k3"), ("zhipu", "glm", "glm-5.3"), ("facebook", "meta", "llama-4"), ("Meta AI", "meta", "llama-4"), ("DeepMind", "gemini", "gemma-4"), ("inceptionlabs", "inception", "mercury-3"), ("google-deepmind", "gemini", "gemma-4"), ("poolsideai", "laguna", "laguna-m.1"), ("Alibaba-NLP", "qwen", "qwen3-8b"), ("cognition.ai", "swe", "swe-2"), ("cognition-ai", "swe", "swe-1.7")):
        foil, own = ("glm-5.3", "glm") if fam == "qwen" else ("qwen3-8b", "qwen")
        f, why = quorum.classify(f"{firm}/{foil}"); assert f == UNKNOWN and f"is {fam}; the model line is {own}" in why, (firm, f, why)
        assert quorum.classify(f"{firm}/{model}") == (fam, "pinned"), (firm, quorum.classify(f"{firm}/{model}"))
    for m, fam in (("google2/claude-opus-5-6", "anthropic"), ("cognitive/qwen3-8b", "qwen"), ("not-stealth/gpt-5", "openai"), (" cognition /swe-2.1", "k3"),
                   ("~moonshotai/swe-2.1", "k3"), ("cognition-ai/swe-2.1", "k3"), ("a/b/c/cognition/swe-2.1", "k3"), ("x/moonshotai/y/swe-2.1", "k3")):
        assert quorum.classify(m) == (fam, "pinned"), (m, quorum.classify(m))
    assert len({quorum._firm(v) for v in quorum.VENDOR_FAMILIES}) == len(quorum.VENDOR_FAMILIES), "two of the table's firms are one"
    quorum.UNRESOLVABLE_VENDORS["some-lab"] = quorum.VENDOR_FAMILIES["a-lab.org"] = "a lab of one's own"        # as someone may add one
    for m, says in (("some.lab/gpt-5", "a lab of one's own"), ("x/somelab /gpt-5", "a lab of one's own"), ("a_lab-org/gpt-5", "vendor path a-lab-org is a lab of one's own")):
        f, why = quorum.classify(m); assert f == UNKNOWN and says in why, (m, f, why)

def helium_and_ergo_check_no_kin(root):
    for n, fam, m in (("he", "gemini", "google/gemini-helium"), ("ne", "gemini", "google/gemini-4-neon"), ("gem", "gemini", "google/gemma-4-31b-it"), ("ergo", "nova", "amazon/ergo-1.0"), ("nova", "nova", "amazon/nova-pro-v1")):
        ROSTER[n] = stub(n, fam, m)
    for m in ("gemini-helium.20261218", "gemini-helium.1", "gemini-heliumx", "ergo-1.0.max", "ergo-1.0x", "ergo-pro", "ergo", "amazon/ergo-lite-v1"):
        assert quorum.classify(m)[0] == UNKNOWN, (m, quorum.classify(m))
    for a, b in (("he", "ne"), ("he", "gem"), ("ergo", "nova")):
        refuses(SameFamilyError, lambda: vet(ROSTER[a], ROSTER[b]), f"{a} verifying {b}"); refuses(SameFamilyError, lambda: vet(ROSTER[b], ROSTER[a]), f"{b} verifying {a}")
    for a, b in (("he", "qoder"), ("ergo", "qoder"), ("he", "ergo")):
        vet(ROSTER[a], ROSTER[b]); vet(ROSTER[b], ROSTER[a])

def swe_lanes():
    for n, fam, m in (("swe21", "k3", "swe-2-1-max"), ("swe21b", "swe", "swe-2.1-high"), ("swe2", "swe", "swe-2-max"), ("moon", "k3", "kimi-code/k3")):
        ROSTER[n] = stub(n, fam, m)

def swe_2_1_checks_neither_of_its_labs(root):
    swe_lanes(); L = ROSTER                                              # devin is SWE-1.7
    for a, b in (("swe21", "moon"), ("swe21", "swe2"), ("swe21", "devin"), ("swe21", "swe21b")):
        refuses(SameFamilyError, lambda: vet(L[a], L[b]), f"{a} verifying {b}")
        refuses(SameFamilyError, lambda: vet(L[b], L[a]), f"{b} verifying {a}")
    for fam in ("k3", "swe", "SWE "):
        refuses(SameFamilyError, lambda: vet(L["swe21"], fam), f"SWE-2.1 verifying work of family {fam}")
    for other in ("qoder", "agy"):                                       # and still checks other labs, and they it
        vet(L["swe21"], L[other]); vet(L[other], L["swe21"])
    vet(L["swe2"], L["moon"]); vet(L["moon"], L["devin"])                # the README says that this is left open
    o = setup(root); o.dispatch("s", "x", "swe21b", min_bytes=1)          # and dispatch asks the same rule
    refuses(SameFamilyError, lambda: o.dispatch("v", "x", "swe2", verifies="s"), "SWE-2 dispatched on SWE-2.1's work")
    refuses(SameFamilyError, lambda: o.dispatch("v", "x", "moon", verifies="s"), "Kimi dispatched on SWE-2.1's work")
    o.dispatch("v", "x", "a", verifies="s", min_bytes=1)
    o.dispatch("v6", "x", "swe21b", verifies="v", min_bytes=1)           # and the ledger's line names both of its labs, on either side
    for line in ("verifying 's' (cross-family k3+swe→stuba)", "verifying 'v' (cross-family stuba→k3+swe)"): assert line in o.ledger.read_text(), line
    o.dispatch("s2", "x", "swe2", min_bytes=1)
    refuses(SameFamilyError, lambda: o.dispatch("v2", "x", "swe21b", verifies="s2"), "SWE-2.1 dispatched on SWE-2's work")
    #                                                                      the summary names both labs, so nobody counts two families
    used = next(l for l in o.summary().splitlines() if "families used" in l)
    assert o.jobs["s"]["family"] == "k3" and o.jobs["s"]["also"] == ["swe"] and o.jobs["v"]["also"] == [], o.jobs["s"]
    assert used.strip() == "families used: worker=['k3 and swe', 'stuba', 'swe']", used
    o.jobs["w"]["also"] = ["swe"]; refuses(RecordMismatchError, lambda: o.dispatch("v4", "x", "b", verifies="w"), "a second lab in the record of a lane that has one")
    del o.jobs["w"]["also"]; assert "'stuba'" in o.summary()             # a job recorded before v0.4 has no such entry
    o.dispatch("v5", "x", "b", verifies="w", min_bytes=1)                 # and is checked as it was
    del o.jobs["s"]["also"]; refuses(RecordMismatchError, lambda: o.dispatch("v3", "x", "a", verifies="s"), "SWE-2.1's job without its second lab")
    for wrong in ([], ["k3"], ["swe", "qwen"], [["swe"]], [{"swe": 1}], "swe", {"swe": 1, "x": 2}, [None], None): refuses(RecordMismatchError, lambda: o.dispatch("v3", "x", "a", verifies="s") if o.jobs["s"].update(also=wrong) is None else 0, f"a record whose second lab is {wrong}")
    assert "'k3'" in o.summary()                                         # and one of None is summed up as none
    try: o.dispatch("v3", "x", "a", verifies="s")
    except RecordMismatchError as e: assert "also=None" in str(e) and "now resolves to 'k3 and swe'" in str(e), e
    o.jobs["s"]["also"] = [" SWE"]; o.dispatch("v7", "x", "a", verifies="s", min_bytes=1)                # the same lab, written otherwise
    o.jobs["s"]["also"] = ["swe"]; o.jobs["s"]["family"] = "swe"; refuses(RecordMismatchError, lambda: o.dispatch("v3", "x", "a", verifies="s"), "SWE-2.1's job as v0.3 recorded it")

def swe_2_1_is_of_an_overseers_lab_twice(root):
    swe_lanes()
    for overseer in ("swe", "k3", "K3 "):
        refuses(OverseerFamilyError, lambda: vet(ROSTER["swe21"], ROSTER["qoder"], overseer=overseer), f"overseer {overseer}")
    vet(ROSTER["swe21"], ROSTER["qoder"], overseer="glm")

def a_shared_lab_is_named_and_not_suggested(root):
    swe_lanes()
    for a, b, says in (("swe21", "devin", "(both count with swe)"), ("swe2", "swe21", "(both count with swe)")):
        try: vet(ROSTER[a], ROSTER[b]); raise AssertionError(f"{a} verifying {b} allowed")
        except SameFamilyError as e: said = str(e)
        offered = said.split("Choose from: ")[1]
        assert says in said and "'agy'" in offered and "'qoder'" in offered, said
        assert ("'moon'" in offered) == (b == "devin") and "'swe21'" not in offered and "'swe2'" not in offered and "'devin'" not in offered, said
    try: vet(ROSTER["swe21"], ROSTER["devin"], overseer="qwen")
    except SameFamilyError as e: assert "'agy'" in str(e) and "'qoder'" not in str(e), f"suggests the overseer's family: {e}"
    try: vet(ROSTER["qoder"], ROSTER["qoder"], overseer="swe")
    except SameFamilyError as e: assert "'moon'" in str(e) and "'agy'" in str(e) and not any(f"'{x}'" in str(e) for x in ("swe21", "swe21b", "swe2", "devin")), f"suggests a lane of the overseer's lab: {e}"
    try: vet(ROSTER["moon"], ROSTER["moon"])
    except SameFamilyError as e: assert "both count" not in str(e), e

def no_other_swe_version_moves(root):
    for m in ("swe", "swe-1", "swe-1.5", "swe-1-7", "swe-1.7-lightning", "swe-2", "swe-2-max", "swe-2-high", "swe-2-2", "swe-2.2", "swe-2.5",
              "swe-21", "swe-2.12", "swe-2-12", "swe-2-1124", "swe-2-20261124", "swe-1.2.1", "swe-12-1", "swe-3", "swe-3-max"):
        assert quorum.classify(m) == ("swe", "pinned"), (m, quorum.classify(m))
    for m in ("swe-2.2x", "swe-1.5x", "swe-max", "swe2.1"):
        assert quorum.classify(m) == (UNKNOWN, "not in MODEL_FAMILIES"), (m, quorum.classify(m))
    f, why = quorum.classify("swe-2.1-qwen3"); assert f == UNKNOWN and "k3 and qwen" in why, (f, why)

def a_version_reads_the_same_with_dots_or_dashes(root):
    def forms(m): return {m, m.replace(".", "-"), re.sub(r"(?<=\d)-(?=\d)", ".", m), m.replace("-", "_"), m.upper()}
    for v in ("1", "1.5", "1.7", "2", "2.0", "2.1", "2.1.0", "2.1.1", "2.1.3", "2.1.12", "2.2", "2.10", "2.12", "3", "3.1"):
        for m in (f"swe-{v}", f"swe-{v}-max", f"cognition/swe-{v}:free"):
            fams = {f: (quorum.model_family(f), quorum.also(f)) for f in forms(m)}
            want = ("k3", {"swe"}) if v.split(".")[:2] == ["2", "1"] else ("swe", set())
            assert all(x == want for x in fams.values()), f"{v}: {want} expected of every spelling: {fams}"
    for m in FLEET:                                                      # of every pin: one family, or that and unknown, which is refused
        fams = {f: quorum.model_family(f) for f in forms(m)}
        assert len(set(fams.values()) - {UNKNOWN}) <= 1, f"one id, two families: {fams}"
    for m, want in (("google/gemini-helium", "gemini"), ("google/gemini-helium-20261218", "gemini"), ("amazon/ergo-1.0", "nova"), ("amazon/ergo-1.0-max:free", "nova")):
        for f in forms(m): assert quorum.model_family(f) == want, (f, quorum.classify(f))

def swe_2_1_may_be_labelled_by_either_lab(root):
    lane = lambda label, m="swe-2-1-max": resolve(Harness("devin", label, ["devin", "--model", m], False, True, "free"))
    for label in ("swe", "k3", " SWE"):                                  # swe is what v0.3.0 asked for
        r = lane(label); assert (r.family, r.also, r.families) == ("k3", {"swe"}, {"k3", "swe"}), r
    for label, m, why in (("openai", "swe-2-1-max", "is family 'k3'"), ("k3", "swe-2-max", "is family 'swe'"), ("swe", "kimi-code/k3", "is family 'k3'")):
        r = lane(label, m); assert r.family == UNKNOWN and why in r.why and r.also == set(), r

def lab_rule_merges(root):
    for a, b in (("amazon/ergo-1.0", "amazon/nova-lite-v1"), ("google/gemini-helium", "gemma-4-31b-it"), ("gemma-4-31b-it", "gemini-3.6-flash-high"), ("meta/muse-glimmer-30b", "meta/llama-3.1-70b-instruct"),
                 ("openai/gpt-oss-120b", "gpt-6-astra"), ("kimi-code/kimi-for-coding", "kimi-code/k3")):
        fa, fb = quorum.model_family(a), quorum.model_family(b)
        assert fa == fb != UNKNOWN, f"{a}={fa} vs {b}={fb}: one lab, two families"

def odd_long_flags_are_unparsed(root):
    for a in ("--modelKimi-K3", "--model-provider", "-mKimi-K3"):
        r = resolve(Harness("x", "qwen", ["x", "-m", "Qwen3.8-Max", a, "y"], True, True, "free"))
        assert r.family == UNKNOWN, f"{a} beside a parsed pin resolved {r.family!r}"

def blocked_job_cannot_be_verified(root):
    o = setup(root); o.jobs["w"]["blocked"] = True
    try:
        o.dispatch("m", "x", "b", verifies="w"); raise AssertionError("a BLOCKED job was verified")
    except ValueError as e:
        assert "BLOCKED" in str(e), e

def dash_m_equals_is_a_pin(root):
    assert resolve(Harness("x", "qwen", ["x", "-m=Qwen3.8-Max"], True, True, "free")).family == "qwen"
    assert resolve(Harness("x", "qwen", ["x", "-m", "Qwen3.8-Max", "-m=Kimi-K3"], True, True, "free")).family == UNKNOWN

def timed_out_output_is_blocked(root):
    ROSTER["chatty"] = stub("chatty", "stuba", "stuba-1", "yes partial-answer | head -c 5000; sleep 120 #{prompt}")
    MODEL_FAMILIES[:0] = [("stuba-", "stuba")]
    o = Op("t7", root=root); j = o.dispatch("c", "x", "chatty", timeout=2, min_bytes=10)
    assert j["timed_out"] and j["bytes"] >= 10 and j["exit"] == -9 and 2 <= j["secs"] < 60, j
    assert re.search(r"BLOCKED \| [0-9a-f]{16} \| 'c' produced 5000 bytes in \d+s \(exit -9\)\.  stderr:  \[quorum\] timeout after 2s; process group killed \|\n$", o.ledger.read_text()), o.ledger.read_text()[-400:]
    assert j["blocked"], "a timed-out partial answer over min_bytes was not blocked"
    try: o.dispatch("m", "x", "qoder", verifies="c"); raise AssertionError("a timed-out partial answer was verified")
    except ValueError as e: assert "BLOCKED" in str(e), e

# --- the record is not trusted over the roster -------------------------------------------
def edited_job_record_refused(root):
    o = setup(root); o.jobs["w"]["family"] = "stubc"                       # record says stubc
    refuses(RecordMismatchError, lambda: o.dispatch("m", "x", "b", verifies="w"), "edited family field")

def handwritten_routed_record_refused(root):
    o = setup(root)
    o.jobs["u"] = {"label": "u", "harness": "qoder-ultimate", "family": "qwen", "role": "worker"}
    refuses(RecordMismatchError, lambda: o.dispatch("m", "x", "b", verifies="u"), "routed job relabelled qwen")

def producer_repointed_between_dispatches(root):
    o = setup(root); ROSTER["a"] = stub("a", "stuba", "stuba-2")        # same label, new pin
    refuses(RecordMismatchError, lambda: o.dispatch("m", "x", "b", verifies="w"), "lane re-pointed")

def forged_record_without_argv_refused(root):
    o = setup(root); j = dict(o.jobs["w"]); del j["argv"]; o.jobs["f"] = j
    refuses(RecordMismatchError, lambda: o.dispatch("m", "x", "b", verifies="f"), "record with no argv")

def output_changed_after_production_refused(root):
    o = setup(root); pathlib.Path(o.jobs["w"]["output"]).write_text("swapped")
    refuses(RecordMismatchError, lambda: o.dispatch("m", "x", "b", verifies="w"), "output swapped")

def unknown_target_refused(root):
    try:
        setup(root).dispatch("m", "x", "b", verifies="nope")
        raise AssertionError("verifying an unknown job was allowed")
    except KeyError:
        pass

def harness_not_in_roster_refused(root):
    o = setup(root); o.jobs["g"] = dict(o.jobs["w"], harness="ghost-lane")      # a1-r7: the class is the contract
    refuses(RecordMismatchError, lambda: o.dispatch("m", "x", "b", verifies="g"), "producer harness not in roster")

def record_without_sha_refused(root):
    o = setup(root); j = dict(o.jobs["w"]); del j["sha"]; o.jobs["s"] = j
    refuses(RecordMismatchError, lambda: o.dispatch("m", "x", "b", verifies="s"), "record with no sha")

def output_deleted_after_production_refused(root):
    o = setup(root); pathlib.Path(o.jobs["w"]["output"]).unlink()
    refuses(RecordMismatchError, lambda: o.dispatch("m", "x", "b", verifies="w"), "output deleted")

def output_that_is_a_directory_refused(root):
    o = setup(root); j = dict(o.jobs["w"], output=root); o.jobs["d"] = j      # a path, but not the work
    refuses(RecordMismatchError, lambda: o.dispatch("m", "x", "b", verifies="d"), "output is a directory")

def check_cli_unknown_harness_is_a_usage_refusal(root):
    r = subprocess.run([sys.executable, str(QDIR / "quorum.py"), "--check", "no-such-lane", "qwen"],
                       capture_output=True, text=True)
    assert r.returncode == 2 and "unknown harness" in r.stdout, (r.returncode, r.stdout[-200:], r.stderr[-200:])

# --- the CLI gate is the same gate -------------------------------------------------------
def check_cli_matches_dispatch(root):
    def cli(*a):
        return subprocess.run([sys.executable, str(QDIR / "quorum.py"), "--check", *a],
                              capture_output=True, text=True).returncode
    cases = {("qoder-ultimate", "k3"): 1, ("qoder-ultimate", "qwen"): 1, ("devin", "routed-unknown"): 1,
             ("kimi", "swe"): 1, ("devin", "K3 "): 0, ("devin", "SWE"): 1, ("qoder", "agy"): 0,
             ("qoder", "qoder-ultimate"): 1, ("devin", "gemini"): 0,
             ("qoder", "made-up-family"): 1, ("qoder", "qwen3"): 1,
             ("qoder", "anthropic"): 0}       # Claude-authored work checked by Qwen: the point
    bad = {k: (cli(*k), v) for k, v in cases.items() if cli(*k) != v}
    assert not bad, f"--check disagrees with the rule: {bad}"
    assert subprocess.run([sys.executable, str(QDIR / "quorum.py"), "--check", "devin", "qwen",
                           "--overseer", "swe"], capture_output=True).returncode == 1, "--overseer ignored"

def check_cli_on_swe_2_1(root):
    code = ("import sys; sys.path.insert(0, %r); import quorum as q; H = q.Harness; sys.argv = ['quorum'] + sys.argv[1:]\n"
            "for n, f, m in (('s21', 'k3', 'swe-2-1-max'), ('s2', 'swe', 'swe-2-max'), ('moon', 'k3', 'kimi-code/k3')): q.ROSTER[n] = H(n, f, ['x', '--model', m], False, True, 'free')\n"
            "sys.exit(q.main())" % str(QDIR))
    for a, b, want in (("s21", "moon", 1), ("moon", "s21", 1), ("s21", "s2", 1), ("s2", "s21", 1), ("s21", "k3", 1), ("s21", "swe", 1), ("s21", "qoder", 0), ("qoder", "s21", 0),
                       ("s2", "moon", 0), ("moon", "s2", 0), ("s2", "k3", 0), ("moon", "swe", 0)):      # what the README says is left open: the day it closes, this row and that page change together
        r = subprocess.run([sys.executable, "-c", code, "--check", a, b], capture_output=True, text=True)
        assert r.returncode == want and ("REFUSED [SameFamilyError]" in r.stdout) == bool(want), (a, b, r.returncode, r.stdout, r.stderr[-300:])

def vet_takes_no_prebuilt_resolution(root):
    try:
        vet(ROSTER["qoder"], quorum.Resolution("made-up-family", None, "forged"))
        raise AssertionError("a caller-built Resolution was trusted")
    except TypeError:
        pass

def suggestions_are_usable(root):
    try:
        vet(ROSTER["qoder"], "qwen")
        raise AssertionError("qwen verifying qwen allowed")
    except SameFamilyError as e:
        for bad in ("qoder-ultimate", "kimi", "'qoder'"):
            assert bad not in str(e), f"suggests {bad}, which would be refused: {e}"

# --- artifacts, labels, process control --------------------------------------------------
def write_once_holds(root):
    o = Op("t2", root=root)
    a = o._path("x-output.md"); a.write_text("first")
    assert o._path("x-output.md") != a, "second artifact would overwrite the first"
    b = o._path("prompts/p.md"); b.write_text("first")
    assert o._path("prompts/p.md").parent == b.parent != o.dir, "versioned prompt left prompts/"

def duplicate_label_refused_retry_versions(root):
    o = setup(root)
    try:
        o.dispatch("w", "y", "a", min_bytes=1)
        raise AssertionError("label reuse silently replaced the job")
    except ValueError:
        pass
    j = o.dispatch("w", "second prompt", "a", min_bytes=1, retry=True)
    assert len(o.attempts["w"]) == 1, "superseded job not kept"
    prompts = sorted(p.name for p in (o.dir / "prompts").iterdir())
    assert prompts == ["prompt-w.md", "prompt-w.v2.md"], f"prompt overwritten: {prompts}"
    assert o.attempts["w"][0]["output"] != j["output"], "output path reused"

def timeout_kills_process_group(root):
    pidf = pathlib.Path(root) / "child.pid"
    ROSTER["slow"] = stub("slow", "stuba", "stuba-1", f"sleep 120 & echo $! > {pidf}; wait #{{prompt}}")
    o = Op("t3", root=root); t0 = time.time()
    j = o.dispatch("s", "x", "slow", timeout=2, min_bytes=1)
    assert time.time() - t0 < 30, "timeout did not return promptly"
    assert j["timed_out"], "timeout not recorded"
    pid = int(pidf.read_text())
    for _ in range(20):
        try:
            os.kill(pid, 0); time.sleep(0.1)
        except ProcessLookupError:
            return
    raise AssertionError(f"grandchild {pid} survived the timeout")

def stdin_is_closed(root):
    # Asserts WHAT stdin is, not merely that `cat` returned: when the suite itself
    # runs with stdin on /dev/null, an inherited stdin also returns at once, and the
    # v3 form of this test passed with the protection removed.
    ROSTER["cat"] = stub("cat", "stuba", "stuba-1",
                         "echo stdin=$(readlink /proc/$$/fd/0); cat; echo read-done #{prompt}")
    # Point THIS process's stdin at an open pipe, so an inherited stdin would be
    # that pipe (and `cat` would block) whatever stdin the suite was started with.
    r, w = os.pipe(); saved = os.dup(0); os.dup2(r, 0)
    try:
        j = Op("t4", root=root).dispatch("c", "x", "cat", timeout=10, min_bytes=1)
    finally:
        os.dup2(saved, 0); os.close(saved); os.close(r); os.close(w)
    out = pathlib.Path(j["output"]).read_text()
    assert not j["timed_out"] and "read-done" in out, "a dispatch reading stdin hung"
    if pathlib.Path("/proc/self/fd/0").exists():
        assert "stdin=/dev/null" in out, f"child stdin was not /dev/null: {out.splitlines()[:1]}"

# --- probes recognise, they do not trust exit 0 ------------------------------------------
def probe_needs_positive_recognition(root):
    fake = pathlib.Path(root) / "fakecli"
    fake.write_text("#!/bin/sh\necho 'Not logged in · Please run /login'\nexit 0\n"); fake.chmod(0o755)
    ROSTER["f"] = Harness("f", "stuba", [str(fake), "--model", "stuba-1"], True, True, "free")
    MODEL_FAMILIES[:0] = [("stuba-", "stuba")]
    PROBE_RECIPES[str(fake)] = [("model-offered", [str(fake)], "{model}")]
    o = Op("t5", root=root)
    assert o.probe(["f"]) == {"f": False}, "exit 0 + 'Not logged in' passed the probe"
    h = hashlib.sha256; said = lambda ok, why, fam="stuba": f"| quorum | — | PROBE | — | f: {ok} — {why} (family={fam}, cost=free, argv {h(json.dumps([str(fake), '--model', 'stuba-1']).encode()).hexdigest()[:16]}, bin {h(f'{fake}:{(s := fake.stat()).st_size}:{s.st_mtime_ns}'.encode()).hexdigest()[:12]}) |"
    last = lambda: re.sub(r"^\| \S+ ", "", o.ledger.read_text().splitlines()[-1]); assert last() == said("FAIL", "model-offered: not-logged-in (exit 0)"), last()      # without its time
    assert o.probes["f"][-1]["checks"] == [{"kind": "model-offered", "exit": 0, "class": "not-logged-in", "out_sha": h("Not logged in · Please run /login\n\n".encode()).hexdigest()[:16]}], o.probes["f"]
    fake.write_text("#!/bin/sh\necho MODEL\necho stuba-1\n")
    assert o.probe(["f"]) == {"f": True}, "a live catalog offering the pin failed"
    assert last() == said("PASS", "exercised: model-offered"), last()
    assert o.probe(["f"], need_web=True) == {"f": True} and last() == said("PASS", "exercised: model-offered; web DECLARED (not exercised)"), last()
    fake.write_text("#!/bin/sh\necho MODEL\necho stuba-2\n")
    assert o.probe(["f"]) == {"f": False}, "a stale pin passed"
    assert last() == said("FAIL", "model-offered: model-not-offered (exit 0) — pin 'stuba-1' not in the live catalog"), last()
    fake.write_text("#!/bin/sh\necho MODEL\necho stuba-1\nexit 3\n")
    assert o.probe(["f"]) == {"f": False}, "recognised text with a failing exit passed"
    assert last() == said("FAIL", "model-offered: nonzero-exit (exit 3)"), last()
    fake.write_text("#!/bin/sh\necho stuba-1\necho 'not logged in'\nexit 3\n")
    assert o.probe(["f"]) == {"f": False}, "nonzero exit passed because login text was present"
    assert last() == said("FAIL", "model-offered: not-logged-in (exit 3)"), last()
    fake.write_text("#!/bin/sh\necho please log in: unauthorized >&2\n"); assert o.probe(["f"]) == {"f": False} and last() == said("FAIL", "model-offered: not-logged-in (exit 0)"), last()      # what it says on its other channel counts
    fake.write_text("#!/bin/sh\necho; exit 0\n"); assert o.probe(["f"]) == {"f": False} and last() == said("FAIL", "model-offered: unrecognised (exit 0)"), last()
    fake.write_text("#!/bin/sh\necho stuba-1; sleep 9\n"); assert o.probe(["f"], timeout=.2) == {"f": False} and last() == said("FAIL", "model-offered: timeout (exit -9)"), last()      # the right list, and no end
    PROBE_RECIPES[str(fake)] = [("auth", [str(fake)], "(?m)^in$")]
    for text, ok, why in (("in", "PASS", "exercised: auth"), ("out", "FAIL", "auth: unrecognised (exit 0)"), ("Not logged in", "FAIL", "auth: not-logged-in (exit 0)")):
        fake.write_text(f"#!/bin/sh\necho {text}\n"); assert o.probe(["f"]) == {"f": ok == "PASS"} and last() == said(ok, why), last()
    ROSTER["f"] = Harness("f", "stuba", [str(fake)], False, True, "free", "No web."); PROBE_RECIPES[str(fake)] = [("model-offered", [str(fake)], "{model}")]      # no pin, no web
    fake.write_text("#!/bin/sh\necho None\n"); assert o.probe(["f"]) == {"f": False} and "model-offered: model-not-offered (exit 0) — pin None" in last() and "family=unknown" in last(), last()
    assert o.probe(["f"], need_web=True) == {"f": False} and "f: FAIL — web required, roster records no web access. No web. (family=unknown" in last(), last()

def the_record_reads_word_by_word(root):
    "the ledger, the jobs and the summary of one operation: T is the clock's time, N a number of seconds"
    sha = lambda s: hashlib.sha256(s.encode()).hexdigest()[:16]
    MODEL_FAMILIES[:0] = [("stuba-", "stuba"), ("stubb-", "stubb")]; long = ",".join(map(str, range(1, 201)))
    ROSTER["a"], ROSTER["b"] = stub("a", "stuba", "stuba-1", "printf answer #{prompt}"), stub("b", "stubb", "stubb-1", "printf checked #{prompt}")
    ROSTER["loose"] = Harness("loose", "stuba", ["bash", "-c", "printf loose #{prompt}"], False, True, "free")
    ROSTER["dumb"] = Harness("dumb", "stubb", ["bash", "-c", "printf 'it|broke\nhere' >&2; exit 4 #{prompt}", "--model", "stubb-1"], False, True, "free", "Its own note.")
    ROSTER["talks"] = stub("talks", "stuba", "stuba-1", f"echo {long} >&2 #{{prompt}}")
    ROSTER["gone"] = Harness("gone", "stubb", [f"{root}/no-such-cli", "--model", "stubb-1"], False, True, "free")
    began = time.time(); o = Op("t11", root=root); assert o.overseer == OVERSEER_FAMILY == "anthropic"
    o.dispatch("w", "x", "a", min_bytes=1); o.dispatch("v", "y", "b", verifies="w", role="checker", min_bytes=1)
    for _ in "23": o.dispatch("w", "z", "a", min_bytes=1, retry=True)
    o.dispatch("l", "x", "loose", min_bytes=1); o.dispatch("d", "x", "dumb"); o.dispatch("k", "x", "talks"); o.dispatch("g", "x", "gone")
    o.dispatch("r", "x", "a", min_bytes=6, retry=True); Op("t11", root=root)      # a retry of nothing is a first try, and an operation opened again begins no second ledger
    said = lambda label, code, note, err: f"'{label}' produced 0 bytes in Ns (exit {code}). {note} stderr: {err}"
    loose = "family unknown: no model pinned in argv; bash runs whatever its config defaults to, so the declared family 'stuba' is a claim only; this output cannot be verified by an independence-checked dispatch"
    rows = [("quorum", "—", "INIT", "—", "Operation opened. Overseer family: anthropic.")]
    for lane, label, v, prompt, what, answer, blocked in (("a", "w", "", "x", "worker 'w'", "answer", None), ("b", "v", "", "y", "checker 'v' verifying 'w' (cross-family stuba→stubb)", "checked", None),
            ("a", "w", ".v2", "z", "worker 'w' (retry #1)", "answer", None), ("a", "w", ".v3", "z", "worker 'w' (retry #2)", "answer", None), ("loose", "l", "", "x", f"worker 'l' — {loose}", "loose", None),
            ("dumb", "d", "", "x", "worker 'd'", "", said("d", 4, "Its own note.", r"it\|broke here")), ("talks", "k", "", "x", "worker 'k'", "", said("k", 0, "", f"{long}\n"[-400:][:150])),
            ("gone", "g", "", "x", "worker 'g'", "", said("g", -1, "", f"FileNotFoundError: [Errno 2] No such file or directory: '{root}/no-such-cli'"[:150])),
            ("a", "r", "", "x", "worker 'r'", "answer", None)):
        rows += [(lane, f"prompt-{label}{v}.md", "DISPATCH", sha(prompt), f"{what}. Output → {label}-output{v}.md."),
                 (lane, f"{label}-output{v}.md", "BLOCKED" if blocked else "COMPLETE", sha(answer), blocked or f"'{label}' returned {len(answer)} bytes in Ns.")]
    want = ["# t11 Execution Ledger", "", "Append-only. Timestamps from the system clock, never estimated.", "", "| Timestamp (UTC) | Actor | Artifact | Event | Hash | Detail |", "|---|---|---|---|---|---|"] + [f"| T | {' | '.join(r)} |" for r in rows]
    clock = r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ"; text = o.ledger.read_text(); got = re.sub(r"in \d+s", "in Ns", re.sub(clock, "T", text)).splitlines()
    for g, w in zip(got, want): assert g == w, f"the ledger has {g!r}, not {w!r}"
    assert len(got) == len(want) and text.endswith("|\n"), got[len(want):]
    for at in re.findall(clock, text): assert int(began) <= calendar.timegm(time.strptime(at, "%Y-%m-%dT%H:%M:%SZ")) <= time.time(), f"{at} is not this moment in UTC"
    j = dict(o.jobs["w"]); assert 0 <= j.pop("secs") < 10, o.jobs
    assert j == {"label": "w", "harness": "a", "family": "stuba", "also": [], "model": "stuba-1", "argv": list(ROSTER["a"].argv), "sha": sha("answer"), "role": "worker", "timed_out": False,
                 "output": str(o.dir / "w-output.v3.md"), "bytes": 6, "exit": 0, "blocked": False, "verifies": None}, j
    assert [x["output"] for x in o.attempts["w"]] == [str(o.dir / "w-output.md"), str(o.dir / "w-output.v2.md")] and "r" not in o.attempts, o.attempts
    line = lambda flag, label, lane, n, v="": f"  {flag:<7} {label:<22} {lane:<15} {n:>7}B Ns{v}"
    want = ["", "t11 — 7 dispatch(es)", "=" * 62, line("ok", "w", "a", 6), line("ok", "v", "b", 7, "  verifies w"), line("ok", "l", "loose", 5), *(line("BLOCKED", x, y, 0) for x, y in (("d", "dumb"), ("k", "talks"), ("g", "gone"))),
            line("ok", "r", "a", 6), "=" * 62, "  blocked: 3/7", "  families used: worker=['stuba', 'stubb', 'unknown'], checker=['stubb']", f"  ledger: {o.ledger}"]
    got = re.sub(r"(?m)B ( +\d+s)(?=$|  verifies)", lambda m: "B Ns" if len(m[1]) == 5 else m[0], o.summary()).split("\n"); assert got == want, [x for x in zip(got, want) if x[0] != x[1]]
    del o.jobs["r"]; assert "  blocked: 3/6" in o.summary() and ">50%" not in o.summary(), o.summary()               # half is not more than half
    del o.jobs["w"]; assert o.summary().split("\n")[-4:-2] == ["  blocked: 3/5", "  >50% BLOCKED — protocol requires stopping and reporting to the operator."], o.summary()
    o.jobs.clear(); assert o.summary().split("\n")[1:4] == ["t11 — 0 dispatch(es)", "=" * 62, "=" * 62] and "  blocked: 0/0" in o.summary(), o.summary()
    ROSTER["any"] = stub("any", "stuba", "auto", "printf any #{prompt}"); o.dispatch("u", "x", "any", min_bytes=1)                       # a routed lane's work cannot be checked either, and its line says so
    assert "| worker 'u' — family routed-unknown: pin 'auto' is a routed alias; this output cannot be verified by an independence-checked dispatch. Output → u-output.md. |\n" in o.ledger.read_text(), o.ledger.read_text()[-600:]

def an_answer_of_200_bytes_is_one(root):
    MODEL_FAMILIES[:0] = [("stuba-", "stuba")]; o = Op("t12", root=root)
    for n in (199, 200): ROSTER["n"] = stub("n", "stuba", "stuba-1", f"printf %0{n}d 0 #{{prompt}}"); j = o.dispatch(f"n{n}", "x", "n"); assert (j["bytes"], j["blocked"]) == (n, n < 200), j

def a_run_that_does_not_end_as_it_should(root):
    "no such program; and a descendant that left the group and still holds the pipe, where what was said so far comes as bytes, or not at all"
    code, out, err, late = quorum.run_isolated([f"{root}/no-such-cli"], 5); assert (code, out, late) == (-1, "", False) and err.startswith("FileNotFoundError: "), (code, out, err, late)
    assert quorum.run_isolated(["sh", "-c", "echo out; echo err >&2; exit 7"], 5) == (7, "out\n", "err\n", False)
    real, asked = quorum.subprocess.Popen, []
    for said, meant in (((b"part\xff", b"why\xff"), ("part\ufffd", "why\ufffd")), ((None, None), ("", "")), (("part", "why"), ("part", "why"))):
        class Holds:
            pid = 2 ** 30                                          # no such group
            def __init__(self, *a, **k): pass
            def communicate(self, timeout): asked.append(timeout); raise subprocess.TimeoutExpired("x", timeout, output=said[0], stderr=said[1])
        quorum.subprocess.Popen = Holds
        try: got = quorum.run_isolated(["x"], 3)
        finally: quorum.subprocess.Popen = real
        assert got == (-9, meant[0], meant[1] + "\n[quorum] pipe still held after group kill\n[quorum] timeout after 3s; process group killed", True), got
    assert asked == [3, 10] * 3, asked

def the_command_line_reads_word_by_word(root):
    for k in set(ROSTER) - {"qoder"}: del ROSTER[k]
    MODEL_FAMILIES[:0] = [("stuba-", "stuba")]; ROSTER["a"] = stub("a", "stuba", "stuba-1"); ROSTER["loose"] = Harness("loose", "stuba", ["bash"], True, False, "cheap", "n" * 61)
    ROSTER["qoder"] = Harness("qoder", "qwen", ["qodercli", "--model", "Qwen3.8-Max"], True, True, "free", "Short.")
    table = [f"quorum {quorum.__version__} — harness roster (empirical; probe-derived)", "",
             "name   declared  resolved  pin          web  shell  cost   notes", "-" * 99,
             "qoder  qwen      qwen      Qwen3.8-Max  yes  yes    free   Short.",
             "a      stuba     stuba     stuba-1      NO   yes    free   ",
             "loose  stuba     unknown   —            yes  no     cheap  " + "n" * 60, "",
             "overseer family: anthropic (default) — excluded from verifying this operation's work", "resolved routed-unknown / unknown: refused on either side of a verification"]
    why = "independence cannot be established — no model pinned in argv; bash runs whatever its config defaults to, so the declared family 'stuba' is a claim only. Pin a model the family table recognises."
    kin = "a (family=stuba) may not verify family=stuba. A family cannot check its own output — same training, same blind spots. Choose from: "
    argv = sys.argv
    for asked, code, want in (([], 0, table), (["--roster"], 0, table), (["--check", "a", "qoder"], 0, ["a (family=stuba) verifying qwen: ALLOWED"]), (["--check", "a", " Qwen"], 0, ["a (family=stuba) verifying qwen: ALLOWED"]),
                              (["--check", "a", "a"], 1, ["a (family=stuba) verifying stuba: REFUSED [SameFamilyError]", f"  {kin}['qoder']"]), (["--check", "a", "a", "--overseer", "QWEN "], 1, ["a (family=stuba) verifying stuba: REFUSED [SameFamilyError]", f"  {kin}[]"]),
                              (["--check", "qoder", "a", "--overseer", "QWEN "], 1, ["qoder (family=qwen) verifying stuba: REFUSED [OverseerFamilyError]", "  qoder shares the Overseer's family (qwen); it cannot provide independent verification of this operation's work."]),
                              (["--check", "loose", "qwen"], 1, ["loose (family=unknown) verifying qwen: REFUSED [UnknownFamilyError]", f"  loose (family=unknown) verifying family=qwen: {why}"]),
                              (["--check", "qoder", "loose"], 1, ["qoder (family=qwen) verifying unknown: REFUSED [UnknownFamilyError]", f"  qoder (family=qwen) verifying family=unknown: {why}"]), (["--check", "x", "a"], 2, ["unknown harness 'x'"])):
        out = io.StringIO(); sys.argv = ["quorum", *asked]
        try:
            with contextlib.redirect_stdout(out): r = quorum.main()
        finally: sys.argv = argv
        assert (r, out.getvalue()) == (code, "\n".join(want) + "\n"), f"{asked}: {r}, {out.getvalue()!r}, not {want!r}"

def the_shipped_recipes_ask_what_they_say(root):
    "devin by its login and its list, qodercli and agy by their lists: each asked of a program of that name that answers as the real one does"
    bins, path = pathlib.Path(root) / "bin", os.environ["PATH"]; bins.mkdir(); o = Op("t10", root=root)
    def asked(name, model, fam, answers, by):
        cases = "".join(f"  '{k}') cat <<'EOT'\n{v}\nEOT\n;;\n" for k, v in answers.items())
        (bins / name).write_text(f'#!/bin/sh\ncase "$*" in\n{cases}  *) exit 3 ;;\nesac\n'); (bins / name).chmod(0o755)
        ROSTER["p"] = Harness("p", fam, [by, "--model", model], True, True, "free"); return o.probe(["p"])["p"]
    os.environ["PATH"] = f"{bins}{os.pathsep}{path}"
    try:
        for name, model, fam, answers in (("devin", "swe-2", "swe", {"auth status": "Status\nLogged in as somebody", "models list": "MODEL\nswe-2  Cognition"}),
                                          ("qodercli", "Qwen3.8-Max", "qwen", {"--list-models": "MODEL\nQwen3.8-Max  1M"}), ("agy", "gemini-4-neon", "gemini", {"models": "gemini-4-neon"})):
            for by in (name, str(bins / name)): assert asked(name, model, fam, answers, by) is True, (name, by, o.probes["p"][-1])
            for k in answers:
                for wrong in ("Not logged in", "", "Not Logged in as somebody", f"my-{model}", f"no {model}"): assert asked(name, model, fam, answers | {k: wrong}, name) is False, (name, k, wrong)
                for said in ("Not logged in", "Please run /login", "please login first", "Unauthorized", "a request unauthorised", "Sign in first"):
                    asked(name, model, fam, answers | {k: said}, name); assert o.probes["p"][-1]["checks"][-1]["class"] == "not-logged-in", (name, k, said, o.probes["p"][-1])
    finally: os.environ["PATH"] = path

def probe_without_recipe_is_declared_only(root):
    ROSTER["s"] = stub("s", "stuba", "stuba-1")
    o = Op("t6", root=root)
    last = lambda: o.ledger.read_text().splitlines()[-1]
    assert o.probe(["s"]) == {"s": False} and "s: FAIL — no exercise recipe for this binary — DECLARED-ONLY; refused (allow_declared=False) (family=" in last(), "no-recipe lane passed as if exercised: " + last()
    assert o.probe(["s"], allow_declared=True) == {"s": True} and "s: PASS — no exercise recipe for this binary — DECLARED-ONLY (family=" in last(), "allow_declared ignored: " + last()

def probe_web_required_needs_declared_web(root):
    # the failure the probe exists for: an operation planned around web access the lane does not have
    fake = pathlib.Path(root) / "webcli"
    fake.write_text("#!/bin/sh\necho MODEL\necho stuba-1\n"); fake.chmod(0o755)
    MODEL_FAMILIES[:0] = [("stuba-", "stuba")]
    PROBE_RECIPES[str(fake)] = [("model-offered", [str(fake)], "{model}")]
    ROSTER["nw"] = Harness("nw", "stuba", [str(fake), "--model", "stuba-1"], False, True, "free")   # no web
    ROSTER["w"] = Harness("w", "stuba", [str(fake), "--model", "stuba-1"], True, True, "free")
    o = Op("t8", root=root)
    assert o.probe(["w"], need_web=True) == {"w": True}, "control: a web lane with a live recipe failed"
    assert o.probe(["nw"], need_web=True) == {"nw": False}, "a lane with no web access passed a web-required probe"
    assert o.probe(["nw"]) == {"nw": True}, "control: the same lane without need_web failed"

def probe_missing_binary_fails_not_crashes(root):
    ROSTER["gone"] = Harness("gone", "stuba", [str(pathlib.Path(root) / "no-such-cli"), "--model", "stuba-1"], True, True, "free")
    MODEL_FAMILIES[:0] = [("stuba-", "stuba")]
    o = Op("t9", root=root)
    assert o.probe(["gone"], allow_declared=True) == {"gone": False}, "a missing binary passed"
    assert re.search(r"gone: FAIL — binary not found \(family=stuba, cost=free, argv [0-9a-f]{16}, bin —\) \|\n$", o.ledger.read_text()), o.ledger.read_text()[-300:]


print("quorum guard tests (v3)")
TESTS = [
    ("stub harness is runnable",                    stub_is_runnable),
    ("cross-family dispatch ACTUALLY RUNS",         cross_family_actually_dispatches),
    ("same family refused [SameFamily]",            same_family_refused),
    ("family compare ignores case/space",           same_family_ignores_case_and_space),
    ("overseer family refused [Overseer]",          overseer_family_refused),
    ("explicit Op overseer is the one enforced",    explicit_overseer_is_used),
    ("an overseer's family must be known [Unknown]", an_overseers_family_must_be_known),
    ("routed alias refused as verifier [Routed]",   routed_alias_refused_as_verifier),
    ("routed alias refused as PRODUCER [Routed]",   routed_alias_refused_as_producer),
    ("relabelled routed lane still routed",         relabelled_routed_lane_still_routed),
    ("new lane on a routed alias refused",          new_lane_on_routed_alias_refused),
    ("routed label variants normalised",            routed_label_variants),
    ("argv pin cannot be edited in place",          argv_pin_cannot_be_edited),
    ("unpinned lane refused [Unknown]",             unpinned_lane_refused),
    ("odd pin spellings make the pin unknown",      odd_pin_spellings_refused),
    ("label contradicting pin refused [Unknown]",   label_contradicting_pin_refused),
    ("unrecognised model id refused [Unknown]",     unrecognised_model_refused),
    ("engine fleet pins all resolve as ruled",      fleet_coverage),
    ("what a caller gets",                          what_a_caller_gets),
    ("unresolvable ids say why",                    unresolvable_ids_say_why),
    ("one lab is one family",                       lab_rule_merges),
    ("joint and derived ids are unknown",           derived_and_joint_ids_are_unknown),
    ("a model on another lab's base is refused",    a_model_on_another_labs_base_is_refused_with_its_base),
    ("NVIDIA's entry is a list",                    nvidias_entry_is_a_list),
    ("BASES.md and the code agree",                 the_page_of_bases_and_the_code_agree),
    ("Ollama is a host and no Llama",               ollama_is_a_host_and_no_llama),
    ("another lab's model as any argument's value", another_labs_model_as_any_value_makes_the_pin_unknown),
    ("SWE-2.1 counts with two labs",                swe_2_1_counts_with_two_labs),
    ("a lab named anywhere is seen",               a_lab_named_anywhere_is_seen),
    ("every line of the table is a name too",       every_line_of_the_table_is_a_name_too),
    ("every entry of the tables has a row",         every_entry_of_the_tables_has_a_row),
    ("what only an odd spelling shows",             what_only_an_odd_spelling_shows),
    ("a name begins and ends where its line says",  a_name_begins_and_ends_where_its_line_says),
    ("a firm's name counts in the path alone",      a_firms_name_counts_as_a_part_of_the_path_alone),
    ("two pins that only fold alike are two",       two_pins_that_only_fold_alike_are_two),
    ("SWE-2.1 named elsewhere names Kimi",          swe_2_1_named_elsewhere_names_kimi),
    ("an id outside ASCII is unknown",              an_id_outside_ascii_is_unknown),
    ("an id holds no sign that no id has",          an_id_holds_no_sign_that_no_id_has),
    ("cognition is a vendor that must agree",       cognition_is_a_vendor_that_must_agree),
    ("a firm is known by its letters and digits",  a_firm_is_known_by_its_letters_and_digits),
    ("Helium and Ergo check none of their kin",     helium_and_ergo_check_no_kin),
    ("SWE-2.1 checks neither of its labs",          swe_2_1_checks_neither_of_its_labs),
    ("SWE-2.1 under an overseer of either lab",     swe_2_1_is_of_an_overseers_lab_twice),
    ("a shared lab is named, and not suggested",    a_shared_lab_is_named_and_not_suggested),
    ("no other SWE version moves",                  no_other_swe_version_moves),
    ("a version reads the same, dots or dashes",   a_version_reads_the_same_with_dots_or_dashes),
    ("SWE-2.1 may be labelled by either lab",       swe_2_1_may_be_labelled_by_either_lab),
    ("odd long model flags are unparsed",           odd_long_flags_are_unparsed),
    ("a BLOCKED job cannot be verified",            blocked_job_cannot_be_verified),
    ("-m=ID is a pin",                              dash_m_equals_is_a_pin),
    ("timed-out partial output is BLOCKED",         timed_out_output_is_blocked),
    ("edited job record refused [Mismatch]",        edited_job_record_refused),
    ("hand-written routed record refused",          handwritten_routed_record_refused),
    ("producer re-pointed between dispatches",      producer_repointed_between_dispatches),
    ("forged record without argv refused",          forged_record_without_argv_refused),
    ("output changed after production refused",     output_changed_after_production_refused),
    ("unknown verify target refused",               unknown_target_refused),
    ("producer harness not in roster [Mismatch]",   harness_not_in_roster_refused),
    ("record without sha refused [Mismatch]",       record_without_sha_refused),
    ("output deleted after production [Mismatch]",  output_deleted_after_production_refused),
    ("output that is a directory [Mismatch]",       output_that_is_a_directory_refused),
    ("--check unknown harness exits 2",             check_cli_unknown_harness_is_a_usage_refusal),
    ("--check is the dispatch rule",                check_cli_matches_dispatch),
    ("--check on SWE-2.1",                          check_cli_on_swe_2_1),
    ("vet() takes no pre-built Resolution",         vet_takes_no_prebuilt_resolution),
    ("refusal suggestions are usable",              suggestions_are_usable),
    ("write-once path never reused",                write_once_holds),
    ("duplicate label refused; retry versions",     duplicate_label_refused_retry_versions),
    ("timeout kills the process group",             timeout_kills_process_group),
    ("stdin closed: no dispatch hangs on input",    stdin_is_closed),
    ("probe: exit 0 is not a pass",                 probe_needs_positive_recognition),
    ("the record reads word by word",               the_record_reads_word_by_word),
    ("an answer of 200 bytes is one",               an_answer_of_200_bytes_is_one),
    ("a run that does not end as it should",        a_run_that_does_not_end_as_it_should),
    ("the command line reads word by word",         the_command_line_reads_word_by_word),
    ("the shipped recipes ask what they say",       the_shipped_recipes_ask_what_they_say),
    ("probe: no recipe = declared only",            probe_without_recipe_is_declared_only),
    ("probe: web required needs declared web",      probe_web_required_needs_declared_web),
    ("probe: a missing binary fails, not crashes",  probe_missing_binary_fails_not_crashes),
]
left = [n for n, f in list(globals().items()) if getattr(f, "__code__", None) and f.__code__.co_varnames[:f.__code__.co_argcount] == ("root",) and f is not setup and f not in [t for _, t in TESTS]]
assert not left, f"written and never run: {left}"
for n, f in TESTS:
    run(n, f)
print(f"\n{'ALL PASS' if not FAILS else 'FAILURES: ' + ', '.join(FAILS)}")
sys.exit(1 if FAILS else 0)

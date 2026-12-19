"""One-command reproduction.

  python3 run_all.py --quick   (~5 min) compile, run all tests, smoke-run each experiment at tiny size
                               into results_quick/, and regenerate tables/figures/audit from the
                               shipped results/.
  python3 run_all.py           (~1.5 h on 2 CPU cores) download data and recompute everything.
"""
import os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable


def sh(cmd, **kw):
    print(">>", cmd if isinstance(cmd, str) else " ".join(cmd), flush=True)
    subprocess.run(cmd, shell=isinstance(cmd, str), check=True, cwd=ROOT, **kw)


def build():
    sh("gcc -O3 -march=native -Wall -Wno-misleading-indentation -o src/engine src/engine.c -lm")
    sh("gcc -O3 -march=native -Wall -o src/fa_sim src/fa_sim.c -lm")


def tests():
    sh([PY, "tests/test_engine.py"]); sh([PY, "tests/test_theory.py"])


def reports():
    sh([PY, "src/make_tables.py"]); sh([PY, "src/make_figures.py"]); sh([PY, "src/audit_numbers.py"])
    for _ in range(3):
        subprocess.run("pdflatex -interaction=nonstopmode manuscript.tex", shell=True, cwd=os.path.join(ROOT, "manuscript"),
                       stdout=subprocess.DEVNULL)


def unpack_results():
    """results/E2_real.tsv is stored gzip-compressed in the repository (GitHub file-size limits)."""
    import gzip
    raw, gz = os.path.join(ROOT, "results", "E2_real.tsv"), os.path.join(ROOT, "results", "E2_real.tsv.gz")
    if not os.path.exists(raw) and os.path.exists(gz):
        print(">> decompressing results/E2_real.tsv.gz", flush=True)
        with gzip.open(gz, "rb") as f, open(raw, "wb") as g:
            shutil.copyfileobj(f, g)


def main():
    quick = "--quick" in sys.argv
    unpack_results()
    build(); tests()
    if quick:
        q = os.path.join(ROOT, "results_quick"); os.makedirs(q, exist_ok=True)
        sh([os.path.join(ROOT, "src", "engine"), "synth", "100000", "10", "3", "20", "1", os.path.join(q, "synth_smoke.tsv"),
            "0.05", "0.02", "0.01", "1", "2", "3"])
        out = subprocess.run([os.path.join(ROOT, "src", "fa_sim"), "100000", "3", "10", "5", "1"], capture_output=True, text=True, check=True).stdout
        open(os.path.join(q, "fa_smoke.tsv"), "w").write(out)
        sh([PY, "-c", "import sys; sys.path.insert(0,'src'); import theory, pandas as pd; "
            "d=pd.read_csv('results_quick/synth_smoke.tsv',sep='\\t',header=None); m=d.groupby(5)[6].mean(); "
            "p=theory.model_population([0.05,0.02,0.01],[1,2,3]); "
            "print('smoke WAND sim',m['WAND'],'theory',round(theory.expected_cost(p,'WAND',100000,10,nodes=2000),1)); "
            "assert d[13].min()==1"])
        reports()
        print("QUICK RUN OK")
        return
    sh([PY, "src/download_data.py"])
    for ds in ("agnews", "dbpedia"):
        for mode in ("random", "orig", "length"):
            sh([PY, "src/build_index.py", ds, mode])
        sh([PY, "src/make_queries.py", ds])
    for d in ("tmp_E1", "tmp_E1b", "tmp_E2", "tmp_E5"):
        shutil.rmtree(os.path.join(ROOT, "results", d), ignore_errors=True)
    for f in ("E2_theory_pred.csv", "E0_fa.csv"):
        p = os.path.join(ROOT, "results", f)
        if os.path.exists(p):
            os.remove(p)
    sh([PY, "src/exp_fa.py"])
    sh([PY, "src/exp_synth.py"]); sh([PY, "src/analyze_E1.py"]); sh([PY, "src/exp_synth_recheck.py"])
    sh([PY, "src/exp_real.py"]); sh([PY, "src/analyze_E2.py"])
    shutil.rmtree(os.path.join(ROOT, "results", "tmp_E6"), ignore_errors=True)
    sh([PY, "src/exp_timing.py"]); sh([PY, "src/analyze_E6.py"])   # timing: run with no other load on the machine
    reports()
    print("FULL RUN OK")


if __name__ == "__main__":
    main()

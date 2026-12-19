"""Download the two public text collections used in the real-data experiments.

Both files are fetched from public GitHub mirrors of the Zhang, Zhao & LeCun (2015)
character-level text-classification benchmarks.  Only the text fields are used;
class labels are ignored.  SHA-256 digests are written to data/dataset_information.json
so that a re-run can confirm it is indexing the same bytes.
"""
import hashlib, json, os, sys, tarfile, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
SOURCES = {
    "agnews_train.csv": "https://raw.githubusercontent.com/mhjabreel/CharCnn_Keras/master/data/ag_news_csv/train.csv",
    "agnews_test.csv": "https://raw.githubusercontent.com/mhjabreel/CharCnn_Keras/master/data/ag_news_csv/test.csv",
    "dbpedia_csv.tar.gz": "https://raw.githubusercontent.com/srhrshr/torchDatasets/master/dbpedia_csv.tar.gz",
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    os.makedirs(RAW, exist_ok=True)
    info = {}
    for name, url in SOURCES.items():
        p = os.path.join(RAW, name)
        if not os.path.exists(p):
            print("downloading", url, file=sys.stderr)
            urllib.request.urlretrieve(url, p)
        info[name] = {"url": url, "bytes": os.path.getsize(p), "sha256": sha256(p)}
    tgz = os.path.join(RAW, "dbpedia_csv.tar.gz")
    if not os.path.exists(os.path.join(RAW, "dbpedia_csv", "train.csv")):
        with tarfile.open(tgz) as t:
            members = [m for m in t.getmembers() if m.name.endswith(".csv") and ".." not in m.name]
            t.extractall(RAW, members=members)
    with open(os.path.join(ROOT, "data", "dataset_information.json"), "w") as f:
        json.dump(info, f, indent=1)
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main()

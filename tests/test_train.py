"""Training end to end on a tiny made-up dataset, so it runs without the private data."""
import csv
import sys

from raksham import data, train
from raksham.predict import load_bundle, predict

SCAMS = {
    "kyc": "your kyc expired share otp now",
    "job": "work from home job pay the fee",
    "prize": "you won a lottery prize claim now",
    "power": "electricity will be cut install app",
}
GENUINE = ["see you at dinner tonight", "the meeting moved to monday", "happy birthday have a great day", "i reached home safely"]


def write_dataset(path):
    templates = [(f"s{kind}{j}", f"{text} v{j}", 1, kind, "test" if j == 2 else "train") for kind, text in SCAMS.items() for j in range(3)]
    templates += [(f"g{k}", f"{GENUINE[k % 4]} v{k}", 0, "none", "test" if k >= 8 else "train") for k in range(12)]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["text", "label", "template_id", "split", "scam_type", "language"])
        for template_id, text, label, kind, split in templates:
            writer.writerows([f"{text} ref{template_id} {i}", label, template_id, split, kind, "english"] for i in range(6))


def test_default_training_needs_no_external_files(tmp_path, monkeypatch):
    dataset = tmp_path / "raksham_scam_dataset.csv"
    write_dataset(dataset)
    load = data.load
    monkeypatch.setattr(data, "load", lambda: load(dataset))
    monkeypatch.setattr(data, "EXTERNAL_PATH", tmp_path / "external" / "uci_sms_spam.tsv")
    monkeypatch.setattr(data, "MODEL_PATH", tmp_path / "models" / "scam_detector.joblib")
    monkeypatch.setattr(data, "REPORTS", tmp_path / "reports")
    monkeypatch.setattr(sys, "argv", ["raksham-train"])

    train.main()

    bundle = load_bundle(tmp_path / "models" / "scam_detector.joblib")
    assert predict(["your kyc expired share otp now"], bundle)[0]["verdict"] == "scam"
    assert (tmp_path / "reports" / "metrics.md").exists()

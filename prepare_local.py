"""Restore only local build inputs from the verified 4.0 source archive."""
import argparse
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

EXPECTED = "55022dd3fdc5097bc3a5c27317178342ed54000bd9f5be4a8c7e76fb99cb57cb"
ROOT = Path(__file__).resolve().parent
INPUTS = (
    "V8/Veri/XAUUSD_TRAIN.csv.gz", "V8/Veri/XAUUSD_UTC.csv.gz",
    "V8/Kanit/akis_ornek.csv", "samples/data.json", "samples/olay.csv",
    "samples/islem_ornek.csv", "samples/takvim_sablonu.csv", "packaging/python.zip",
    "packaging/signature", "legacy/FAZ3_Regresyon.zip",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    with args.archive.open("rb") as src:
        if sha256(src.read()).hexdigest() != EXPECTED:
            raise SystemExit("Beklenen 4.0 kaynak ZIP özetiyle eşleşmiyor.")
        src.seek(0)
        with ZipFile(src) as z:
            for name in INPUTS:
                target = ROOT / name
                if not target.resolve().is_relative_to(ROOT) or target.is_symlink():
                    raise SystemExit("Geçersiz hedef " + name)
                data = z.read("PriceAction_Lab_4_0_Kaynak_Kod/" + name)
                if target.exists():
                    if target.read_bytes() != data:
                        raise SystemExit("Yerel dosya farklı. Üzerine yazılmadı " + name)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open("xb") as dst:
                    dst.write(data)
                print(name)


if __name__ == "__main__":
    main()

"""Pencarian data terstruktur lokal (Direktori LBH dan referensi KBLI)."""

from pathlib import Path
import pandas as pd
from src.config import STRUCTURED_DATA_DIR


def load_lbh_directory(csv_path: Path | None = None) -> pd.DataFrame:
    """Memuat daftar Lembaga Bantuan Hukum (LBH) terakreditasi dari CSV."""
    target = csv_path or (STRUCTURED_DATA_DIR / "lbh_directory.csv")
    if not target.exists():
        return pd.DataFrame(columns=["nama", "wilayah", "alamat", "kontak", "akreditasi"])
    return pd.read_csv(target)


def search_lbh(region_query: str, limit: int = 5) -> list[dict]:
    """Mencari LBH berdasarkan nama wilayah/kota/provinsi."""
    df = load_lbh_directory()
    if df.empty or not region_query.strip():
        return []
    mask = df.apply(
        lambda row: region_query.lower() in " ".join(row.astype(str)).lower(),
        axis=1,
    )
    return df[mask].head(limit).to_dict(orient="records")

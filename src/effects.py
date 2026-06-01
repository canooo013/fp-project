"""
effects.py — All I/O and Side-Effect Functions
===============================================
This module is the ONLY place where side effects occur:
  - Reading CSV files from disk
  - Writing JSON / PNG files to disk
  - Printing to terminal

The core pipeline (pipeline.py) has ZERO I/O.
"""

from __future__ import annotations
import json
import os
from pathlib import Path

import pandas as pd

from monads import Either, Right, Left


# ─────────────────────────────────────────────
#  INPUT EFFECTS — reading from disk
# ─────────────────────────────────────────────

def load_csv(filepath: str) -> Either:
    """
    Effectful: read a CSV file from disk.
    Returns Right(DataFrame) or Left(error_message).
    Replaces bare try/except with Either.try_apply.
    """
    return Either.try_apply(pd.read_csv, filepath, low_memory=False)


# ─────────────────────────────────────────────
#  OUTPUT EFFECTS — writing to disk
# ─────────────────────────────────────────────

def ensure_output_dir(path: str = "output") -> None:
    """Effectful: create output directory if it doesn't exist."""
    Path(path).mkdir(parents=True, exist_ok=True)


def save_json(data: dict | list, filepath: str) -> Either:
    """
    Effectful: write data to a JSON file.
    Returns Right(filepath) or Left(error).
    """
    def _write():
        ensure_output_dir(os.path.dirname(filepath) or ".")
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2, default=str)
        return filepath

    return Either.try_apply(_write)


def save_dataframe_to_json(df: pd.DataFrame, filepath: str) -> Either:
    """Effectful: convert DataFrame to JSON and write to disk."""
    return save_json(df.to_dict(orient="records"), filepath)


def save_figure(fig, filepath: str) -> Either:
    """Effectful: save a matplotlib figure to disk."""
    def _save():
        ensure_output_dir(os.path.dirname(filepath) or ".")
        fig.savefig(filepath, dpi=150, bbox_inches="tight")
        return filepath

    return Either.try_apply(_save)


# ─────────────────────────────────────────────
#  TERMINAL EFFECTS — printing
# ─────────────────────────────────────────────

def print_banner(title: str) -> None:
    """Effectful: print a formatted section banner."""
    width = 60
    print("\n" + "═" * width)
    print(f"  {title}")
    print("═" * width)


def print_summary(stats: dict) -> None:
    """Effectful: pretty-print summary statistics."""
    print_banner("DATASET SUMMARY")
    for key, value in stats.items():
        label = key.replace("_", " ").title()
        print(f"  {label:<25} {value}")


def print_top_emitters(df: pd.DataFrame) -> None:
    """Effectful: print top emitters table to terminal."""
    print_banner("TOP CO2 EMITTERS (Latest Year)")
    print(f"  {'Rank':<5} {'Country':<25} {'CO2 (Mt)':<15} {'Per Capita (t)'}")
    print("  " + "-" * 55)
    for i, (_, row) in enumerate(df.iterrows(), 1):
        per_cap = f"{row.get('co2_per_capita', 0):.2f}" if row.get("co2_per_capita") else "N/A"
        print(f"  {i:<5} {row['country']:<25} {row['co2']:<15.2f} {per_cap}")


def print_pipeline_result(result) -> None:
    """Effectful: report pipeline success or failure."""
    if result.is_right():
        print("\n  ✓ Pipeline completed successfully.")
    else:
        print(f"\n  ✗ Pipeline failed: {result.error}")


def log_error(message: str) -> None:
    """Effectful: print an error message."""
    print(f"  [ERROR] {message}")

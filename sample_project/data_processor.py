"""
data_processor.py
sample module included so the doc agent has something real to demonstrate on
"""

from dataclasses import dataclass
from typing import Optional
import statistics


@dataclass
class Record:
    """a single data record"""
    name: str
    value: float
    tag: Optional[str] = None


def load_records(filepath):
    """
    load records from a csv file (name,value,tag format)
    lines starting with # are treated as comments
    """
    records = []
    with open(filepath) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split(",")
            name = parts[0].strip()
            value = float(parts[1].strip())
            tag = parts[2].strip() if len(parts) > 2 else None
            records.append(Record(name=name, value=value, tag=tag))
    return records


def filter_by_tag(records, tag):
    """return only records with the given tag"""
    return [r for r in records if r.tag == tag]


def compute_stats(records):
    """compute basic stats over record values - count, mean, median, stdev, min, max"""
    if not records:
        return {}
    vals = [r.value for r in records]
    return {
        "count": len(vals),
        "mean": round(statistics.mean(vals), 4),
        "median": round(statistics.median(vals), 4),
        "stdev": round(statistics.stdev(vals), 4) if len(vals) > 1 else 0.0,
        "min": min(vals),
        "max": max(vals)
    }


def normalize(records):
    """min-max normalize values to [0, 1], returns new list"""
    if not records:
        return []
    vals = [r.value for r in records]
    lo, hi = min(vals), max(vals)
    if lo == hi:
        return [Record(r.name, 0.5, r.tag) for r in records]
    return [Record(r.name, round((r.value - lo) / (hi - lo), 6), r.tag) for r in records]
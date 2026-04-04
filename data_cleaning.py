"""
Data Cleaning Script for AI CDSS
Removes duplicates, validates data quality, and generates cleaning report
"""

import pandas as pd
import numpy as np
from pathlib import Path
import json
from datetime import datetime

# Configuration
INPUT_FILE = "dataset/Final_Augmented_dataset_Diseases_and_Symptoms.csv"
OUTPUT_FILE = "dataset/cleaned_data.csv"
REPORT_FILE = "dataset/data_cleaning_report.json"
MIN_SAMPLES_PER_DISEASE = 2


def load_data(filepath):
    """Load dataset"""
    print(f"Loading data from {filepath}...")
    df = pd.read_csv(filepath)
    print(f"✓ Loaded: {df.shape[0]} rows × {df.shape[1]} columns")
    return df


def check_missing_values(df):
    """Check for missing values"""
    print("\n=== MISSING VALUES CHECK ===")
    missing = df.isnull().sum()
    missing_pct = (missing / len(df) * 100)
    
    has_missing = missing[missing > 0]
    if len(has_missing) == 0:
        print("✓ No missing values found!")
        return {}
    else:
        print(f"Found missing values in {len(has_missing)} columns:")
        missing_report = {}
        for col in has_missing.index:
            count = has_missing[col]
            pct = missing_pct[col]
            print(f"  {col}: {count} ({pct:.2f}%)")
            missing_report[col] = {"count": int(count), "percentage": float(pct)}
        return missing_report


def detect_duplicates(df):
    """Detect exact duplicate rows"""
    print("\n=== DUPLICATE DETECTION ===")
    
    # Exact duplicates
    duplicates = df.duplicated().sum()
    duplicates_pct = (duplicates / len(df) * 100) if len(df) > 0 else 0
    
    print(f"Total rows: {len(df)}")
    print(f"Exact duplicate rows: {duplicates}")
    print(f"Duplicate percentage: {duplicates_pct:.2f}%")
    
    duplicate_report = {
        "total_rows": len(df),
        "exact_duplicates": int(duplicates),
        "duplicate_percentage": float(duplicates_pct)
    }
    
    # Duplicates per disease (if disease column exists)
    if 'diseases' in df.columns:
        print("\nDiseases with most duplicates:")
        dup_df = df[df.duplicated(keep=False)].copy()
        if len(dup_df) > 0:
            dup_counts = dup_df['diseases'].value_counts()
            top_dups = dup_counts.head(10).to_dict()
            print(f"  Top 10 diseases with duplicates:")
            for disease, count in top_dups.items():
                print(f"    {disease}: {count}")
            duplicate_report["top_duplicate_diseases"] = top_dups
    
    return duplicate_report


def remove_duplicates(df):
    """Remove exact duplicate rows"""
    print("\n=== REMOVING DUPLICATES ===")
    before = len(df)
    df_cleaned = df.drop_duplicates()
    after = len(df_cleaned)
    removed = before - after
    
    print(f"Before: {before} rows")
    print(f"After: {after} rows")
    print(f"✓ Removed: {removed} duplicate rows")
    
    return df_cleaned


def filter_by_disease_frequency(df, min_samples=MIN_SAMPLES_PER_DISEASE):
    """Filter out diseases with insufficient samples"""
    print(f"\n=== FILTERING BY DISEASE FREQUENCY (min_samples >= {min_samples}) ===")
    
    if 'diseases' not in df.columns:
        print("⚠ 'diseases' column not found, skipping disease filtering")
        return df
    
    before = len(df)
    disease_counts = df['diseases'].value_counts()
    
    print(f"Total unique diseases: {len(disease_counts)}")
    print(f"Diseases with < {min_samples} samples: {(disease_counts < min_samples).sum()}")
    
    # Filter to valid diseases
    valid_diseases = disease_counts[disease_counts >= min_samples].index.tolist()
    df_filtered = df[df['diseases'].isin(valid_diseases)].copy()
    
    after = len(df_filtered)
    removed = before - after
    
    print(f"Before: {before} rows")
    print(f"After: {after} rows")
    print(f"✓ Removed: {removed} rows from diseases with insufficient samples")
    
    return df_filtered


def check_data_types(df):
    """Validate data types"""
    print("\n=== DATA TYPES CHECK ===")
    print("Checking if all symptom columns are binary (0/1)...")
    
    # Quick check: only look at non-disease columns
    symptom_cols = [col for col in df.columns if col != 'diseases']
    
    issues = []
    for col in symptom_cols:
        unique_vals = set(df[col].unique())
        if not unique_vals.issubset({0, 1}):
            issues.append({
                "column": col,
                "unique_values": len(unique_vals),
                "values": sorted(list(unique_vals))
            })
    
    if issues:
        print(f"⚠ Found {len(issues)} columns with non-binary values:")
        for issue in issues[:5]:  # Show first 5
            print(f"  {issue['column']}: {issue['unique_values']} unique values")
    else:
        print(f"✓ All {len(symptom_cols)} symptom columns are binary (0/1)")
    
    return issues


def generate_statistics(df):
    """Generate dataset statistics"""
    print("\n=== DATASET STATISTICS ===")
    
    stats = {
        "total_rows": len(df),
        "total_columns": len(df.columns),
        "symptom_columns": len(df.columns) - 1 if 'diseases' in df.columns else len(df.columns)
    }
    
    if 'diseases' in df.columns:
        disease_counts = df['diseases'].value_counts()
        stats["unique_diseases"] = len(disease_counts)
        stats["disease_distribution"] = {
            "min": int(disease_counts.min()),
            "max": int(disease_counts.max()),
            "mean": float(disease_counts.mean()),
            "median": float(disease_counts.median())
        }
        
        print(f"Total rows: {stats['total_rows']}")
        print(f"Total columns: {stats['total_columns']}")
        print(f"Symptom columns: {stats['symptom_columns']}")
        print(f"Unique diseases: {stats['unique_diseases']}")
        print(f"Disease distribution:")
        print(f"  Min samples per disease: {stats['disease_distribution']['min']}")
        print(f"  Max samples per disease: {stats['disease_distribution']['max']}")
        print(f"  Mean samples per disease: {stats['disease_distribution']['mean']:.2f}")
        print(f"  Median samples per disease: {stats['disease_distribution']['median']:.0f}")
    
    return stats


def save_cleaned_data(df, output_path):
    """Save cleaned dataset"""
    print(f"\n=== SAVING CLEANED DATA ===")
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
    file_size_mb = Path(output_path).stat().st_size / (1024 * 1024)
    print(f"✓ Saved to: {output_path}")
    print(f"  File size: {file_size_mb:.2f} MB")


def save_report(report, output_path):
    """Save cleaning report as JSON"""
    print(f"\n=== SAVING REPORT ===")
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w') as f:
        json.dump(report, f, indent=2)
    
    print(f"✓ Report saved to: {output_path}")


def main():
    """Main cleaning pipeline"""
    print("=" * 60)
    print("AI CDSS DATA CLEANING PIPELINE")
    print("=" * 60)
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    # Initialize report
    report = {
        "timestamp": datetime.now().isoformat(),
        "input_file": INPUT_FILE,
        "output_file": OUTPUT_FILE,
        "steps": {}
    }
    
    # Step 1: Load data
    df = load_data(INPUT_FILE)
    report["steps"]["loading"] = {"rows": len(df), "columns": len(df.columns)}
    
    # Step 2: Check initial statistics
    initial_stats = generate_statistics(df)
    report["steps"]["initial_statistics"] = initial_stats
    
    # Step 3: Check missing values
    missing_report = check_missing_values(df)
    report["steps"]["missing_values"] = missing_report
    
    # Step 4: Detect duplicates
    dup_report = detect_duplicates(df)
    report["steps"]["duplicate_detection"] = dup_report
    
    # Step 5: Remove duplicates
    df = remove_duplicates(df)
    report["steps"]["after_duplicate_removal"] = {
        "rows": len(df),
        "columns": len(df.columns)
    }
    
    # Step 6: Check data types
    dtype_report = check_data_types(df)
    if dtype_report:
        report["steps"]["data_type_issues"] = dtype_report
    
    # Step 7: Filter by disease frequency
    df = filter_by_disease_frequency(df, MIN_SAMPLES_PER_DISEASE)
    report["steps"]["after_disease_filtering"] = {
        "rows": len(df),
        "columns": len(df.columns)
    }
    
    # Step 8: Final statistics
    final_stats = generate_statistics(df)
    report["steps"]["final_statistics"] = final_stats
    
    # Step 9: Save cleaned data
    save_cleaned_data(df, OUTPUT_FILE)
    report["steps"]["output"] = {"rows": len(df), "file": OUTPUT_FILE}
    
    # Step 10: Save report
    save_report(report, REPORT_FILE)
    report["steps"]["report"] = {"file": REPORT_FILE}
    
    # Summary
    print("\n" + "=" * 60)
    print("CLEANING SUMMARY")
    print("=" * 60)
    print(f"Initial rows: {initial_stats['total_rows']}")
    print(f"Final rows: {final_stats['total_rows']}")
    print(f"Total rows removed: {initial_stats['total_rows'] - final_stats['total_rows']}")
    
    if 'diseases' in df.columns:
        print(f"\nDiseases:")
        print(f"  Initial: {dup_report.get('total_rows', 'N/A')}")
        print(f"  Final: {final_stats['unique_diseases']}")
    
    print(f"\n✓ Data cleaning complete!")
    print(f"✓ Cleaned data saved to: {OUTPUT_FILE}")
    print(f"✓ Report saved to: {REPORT_FILE}")
    print("=" * 60)


if __name__ == "__main__":
    main()

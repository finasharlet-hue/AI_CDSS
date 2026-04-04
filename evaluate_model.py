"""
Evaluate the trained model on test data
Displays accuracy, precision, recall, and F1 scores
"""

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
import joblib

# Load cleaned data
print("=== LOADING DATA ===")
data = pd.read_csv("dataset/cleaned_data.csv")
print(f"✓ Loaded: {data.shape[0]} rows × {data.shape[1]} columns")
print(f"✓ Diseases: {data['diseases'].nunique()}")

# Prepare features and target
X = data.drop("diseases", axis=1)
y = data["diseases"]

# Split data (same as training)
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

print(f"\n=== DATA SPLIT ===")
print(f"Training samples: {len(X_train)}")
print(f"Testing samples: {len(X_test)}")

# Load trained model
print(f"\n=== LOADING TRAINED MODEL ===")
model = joblib.load("cdss_model.pkl")
print(f"✓ Model loaded: {model}")

# Get predictions
print(f"\n=== EVALUATING MODEL ===")
y_pred = model.predict(X_test)

# Calculate metrics
accuracy = accuracy_score(y_test, y_pred)
precision_macro = precision_score(y_test, y_pred, average='macro', zero_division=0)
precision_weighted = precision_score(y_test, y_pred, average='weighted', zero_division=0)
recall_macro = recall_score(y_test, y_pred, average='macro', zero_division=0)
recall_weighted = recall_score(y_test, y_pred, average='weighted', zero_division=0)
f1_macro = f1_score(y_test, y_pred, average='macro', zero_division=0)
f1_weighted = f1_score(y_test, y_pred, average='weighted', zero_division=0)

# Training accuracy for comparison
train_accuracy = model.score(X_train, y_train)

# Display results
print("\n" + "=" * 70)
print("MODEL PERFORMANCE METRICS")
print("=" * 70)

print(f"\n📊 OVERALL ACCURACY")
print(f"  Test Accuracy:     {accuracy:.4f} ({accuracy*100:.2f}%)")
print(f"  Training Accuracy: {train_accuracy:.4f} ({train_accuracy*100:.2f}%)")
print(f"  Overfitting Gap:   {train_accuracy - accuracy:.4f}")

print(f"\n📈 PRECISION (How many predicted cases are correct)")
print(f"  Macro Average:     {precision_macro:.4f}")
print(f"  Weighted Average:  {precision_weighted:.4f}")

print(f"\n🎯 RECALL (What percentage of actual cases were found)")
print(f"  Macro Average:     {recall_macro:.4f}")
print(f"  Weighted Average:  {recall_weighted:.4f}")

print(f"\n🔄 F1-SCORE (Balance between precision and recall)")
print(f"  Macro Average:     {f1_macro:.4f}")
print(f"  Weighted Average:  {f1_weighted:.4f}")

print(f"\n📋 DATASET INFORMATION")
print(f"  Total samples:     {len(data)}")
print(f"  Number of diseases: {data['diseases'].nunique()}")
print(f"  Number of symptoms: {len(X.columns)}")

# Cross-validation
print(f"\n=== CROSS-VALIDATION (5-fold) ===")
try:
    cv_scores = cross_val_score(model, X_train, y_train, cv=5, scoring='accuracy', n_jobs=-1)
    print(f"CV Scores: {[f'{s:.4f}' for s in cv_scores]}")
    print(f"Mean CV Score: {cv_scores.mean():.4f} (+/- {cv_scores.std():.4f})")
except Exception as e:
    print(f"⚠ Cross-validation skipped: {e}")

# Feature importance
print(f"\n=== TOP 10 MOST IMPORTANT SYMPTOMS ===")
importances = model.feature_importances_
feature_names = X.columns
top_indices = np.argsort(importances)[::-1][:10]
for i, idx in enumerate(top_indices, 1):
    print(f"{i:2d}. {feature_names[idx]:40s} - {importances[idx]:.4f}")

# Per-disease metrics for top diseases
print(f"\n=== PER-DISEASE PERFORMANCE (Top 10 diseases by frequency) ===")
top_diseases = y_test.value_counts().head(10).index.tolist()

print(f"\n{'Disease':<40} {'Precision':<12} {'Recall':<12} {'F1-Score':<12} {'Support':<8}")
print("-" * 84)

for disease in top_diseases:
    disease_mask = y_test == disease
    if disease_mask.sum() == 0:
        continue
    
    pred_mask = y_pred == disease
    tp = ((y_pred == disease) & (y_test == disease)).sum()
    fp = ((y_pred == disease) & (y_test != disease)).sum()
    fn = ((y_pred != disease) & (y_test == disease)).sum()
    
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0
    f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
    support = disease_mask.sum()
    
    print(f"{disease:<40} {precision:<12.4f} {recall:<12.4f} {f1:<12.4f} {support:<8}")

print("\n" + "=" * 70)
print(f"✓ Evaluation complete!")
print("=" * 70)

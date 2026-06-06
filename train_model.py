import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, classification_report, confusion_matrix
import joblib
import numpy as np

# Load dataset
data = pd.read_csv("dataset/cleaned_data_original.csv")

print(f"Loaded dataset: {data.shape}")
print(f"Unique diseases: {data['diseases'].nunique()}")

# Remove exact duplicates
print(f"\n=== DATA CLEANING ===")
duplicates_before = data.duplicated().sum()
print(f"Exact duplicate rows found: {duplicates_before}")
data = data.drop_duplicates()
print(f"After removing duplicates: {data.shape}")
print(f"Rows removed: {duplicates_before}")

# This ensures stratified split works properly
min_samples_per_disease = 2
disease_counts = data['diseases'].value_counts()
valid_diseases = disease_counts[disease_counts >= min_samples_per_disease].index.tolist()
data = data[data['diseases'].isin(valid_diseases)]

print(f"After filtering (diseases with ≥{min_samples_per_disease} samples): {data.shape}")
print(f"Unique diseases kept: {data['diseases'].nunique()}")

# Features and target
X = data.drop("diseases", axis=1)
y = data["diseases"]

print(f"\n=== DATASET INFO ===")
print(f"Total samples: {len(data)}")
print(f"Number of diseases: {len(y.unique())}")
print(f"Number of symptoms: {len(X.columns)}")
print(f"Disease distribution (top 10):")
print(y.value_counts().head(10))

# Split data into train/test
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

print(f"\n=== TRAIN/TEST SPLIT ===")
print(f"Training samples: {len(X_train)}")
print(f"Testing samples: {len(X_test)}")

# Train model
print(f"\n=== TRAINING ===")
# Memory-efficient parameters
model = RandomForestClassifier(
    n_estimators=100, 
    max_depth=20,
    max_features='sqrt',
    min_samples_split=5,
    min_samples_leaf=2,
    random_state=42, 
    n_jobs=-1,
    verbose=1
)

print("Training RandomForest model...")
model.fit(X_train, y_train)

# Save model
joblib.dump(model, "cdss_model.pkl")
print("Model saved to cdss_model.pkl")

# Get predictions
print(f"\n=== EVALUATION ON TEST SET ===")
y_pred = model.predict(X_test)

# Calculate metrics
accuracy = accuracy_score(y_test, y_pred)
precision_macro = precision_score(y_test, y_pred, average='macro', zero_division=0)
precision_weighted = precision_score(y_test, y_pred, average='weighted', zero_division=0)
recall_macro = recall_score(y_test, y_pred, average='macro', zero_division=0)
recall_weighted = recall_score(y_test, y_pred, average='weighted', zero_division=0)
f1_macro = f1_score(y_test, y_pred, average='macro', zero_division=0)
f1_weighted = f1_score(y_test, y_pred, average='weighted', zero_division=0)

print(f"Accuracy:           {accuracy:.4f}")
print(f"\nPrecision (Macro):  {precision_macro:.4f}  (average across all diseases)")
print(f"Precision (Weighted): {precision_weighted:.4f}  (weighted by disease frequency)")
print(f"\nRecall (Macro):     {recall_macro:.4f}  (average across all diseases)")
print(f"Recall (Weighted):  {recall_weighted:.4f}  (weighted by disease frequency)")
print(f"\nF1-Score (Macro):   {f1_macro:.4f}")
print(f"F1-Score (Weighted): {f1_weighted:.4f}")

# Cross-validation
# print(f"\n=== CROSS-VALIDATION (5-fold) ===")
# cv_scores = cross_val_score(model, X_train, y_train, cv=5, scoring='accuracy', n_jobs=-1)
# print(f"CV Scores: {[f'{s:.4f}' for s in cv_scores]}")
# print(f"Mean CV Score: {cv_scores.mean():.4f} (+/- {cv_scores.std():.4f})")

# Training accuracy
train_accuracy = model.score(X_train, y_train)
print(f"\n=== TRAINING PERFORMANCE ===")
print(f"Training Accuracy: {train_accuracy:.4f}")
print(f"Test Accuracy:     {accuracy:.4f}")
print(f"Difference (Overfitting check): {train_accuracy - accuracy:.4f}")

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

print(f"{'Disease':<40} {'Precision':<12} {'Recall':<12} {'F1-Score':<12} {'Support':<8}")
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


print(f"✓ Model trained with {len(X.columns)} symptoms")
print(f"✓ Can classify {len(y.unique())} diseases")
print(f"✓ Test Accuracy: {accuracy:.2%}")
print(f"✓ Precision (Macro): {precision_macro:.2%}")
print(f"✓ Recall (Macro): {recall_macro:.2%}")

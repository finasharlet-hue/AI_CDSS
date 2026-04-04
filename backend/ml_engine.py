"""Machine learning engine for diagnosis prediction"""
import pandas as pd
import numpy as np
import joblib
import os
import logging
from difflib import get_close_matches

logger = logging.getLogger(__name__)

class DiagnosisEngine:
    """ML engine for disease prediction"""
    
    def __init__(self, model_path):
        self.model = None
        self.model_path = model_path
        self.available_symptoms = []
        self.load_model()
    
    def load_model(self):
        """Load the trained model"""
        try:
            if os.path.exists(self.model_path):
                self.model = joblib.load(self.model_path)
                # Get available symptoms from model
                if hasattr(self.model, 'feature_names_in_'):
                    self.available_symptoms = list(self.model.feature_names_in_)
                logger.info(f"Model loaded. Features: {len(self.available_symptoms)}")
            else:
                logger.warning(f"Model not found at {self.model_path}")
        except Exception as e:
            logger.error(f"Error loading model: {e}")
    
    def predict(self, symptoms_dict):
        """
        Predict disease from symptoms
        
        Args:
            symptoms_dict: dict with symptom names as keys and 1/0 as values
            
        Returns:
            tuple: (disease, confidence, risk_level)
        """
        if not self.model:
            logger.error("Model not loaded")
            return "Unknown", 0, "LOW"
        
        try:
            # Create feature vector
            feature_vector = []
            for symptom in self.available_symptoms:
                feature_vector.append(symptoms_dict.get(symptom, 0))
            
            # Check if any symptoms were matched
            total_symptoms = sum(feature_vector)
            logger.info(f"Feature vector: {feature_vector}, Total symptoms matched: {total_symptoms}")
            
            # Predict
            df = pd.DataFrame([feature_vector], columns=self.available_symptoms)
            prediction = self._to_python_type(self.model.predict(df)[0])
            probabilities = self.model.predict_proba(df)[0]
            confidence = round(float(max(probabilities)) * 100, 2)
            
            # Determine risk level based on disease type
            risk_level = self._get_risk_level(prediction, confidence)
            
            logger.info(f"Prediction: {prediction}, Confidence: {confidence}, Risk: {risk_level}")
            return prediction, confidence, risk_level
        
        except Exception as e:
            logger.error(f"Prediction error: {e}")
            return "Unknown", 0, "LOW"
    
    def predict_top_k(self, symptoms_dict, k=5):
        """
        Get top K disease predictions with confidence scores
        
        Args:
            symptoms_dict: dict with symptom names as keys and 1/0 as values
            k: number of top predictions to return (default 5)
            
        Returns:
            list: List of dicts with disease, confidence, and risk_level
        """
        if not self.model:
            logger.error("Model not loaded")
            return []
        
        try:
            # Create feature vector
            feature_vector = []
            for symptom in self.available_symptoms:
                feature_vector.append(symptoms_dict.get(symptom, 0))
            
            # Check if any symptoms were matched
            total_symptoms = sum(feature_vector)
            logger.info(f"Feature vector: {feature_vector}, Total symptoms matched: {total_symptoms}")
            
            # Get predictions with probabilities
            df = pd.DataFrame([feature_vector], columns=self.available_symptoms)
            probabilities = self.model.predict_proba(df)[0]
            class_labels = self.model.classes_
            
            # Get top K predictions
            top_k_indices = np.argsort(probabilities)[::-1][:k]
            
            results = []
            for idx in top_k_indices:
                disease = self._to_python_type(class_labels[idx])
                confidence = round(float(probabilities[idx]) * 100, 2)
                risk_level = self._get_risk_level(disease, confidence)
                
                results.append({
                    'disease': disease,
                    'confidence': float(confidence),
                    'risk_level': str(risk_level)
                })
            
            logger.info(f"Top {k} predictions: {[r['disease'] for r in results]}")
            return results
        
        except Exception as e:
            logger.error(f"Top-K prediction error: {e}")
            return []
    
    def _to_python_type(self, value):
        """Convert numpy types to Python native types"""
        if isinstance(value, np.integer):
            return int(value)
        elif isinstance(value, np.floating):
            return float(value)
        elif isinstance(value, np.ndarray):
            return value.tolist()
        else:
            return str(value)
    
    def _get_risk_level(self, disease, confidence):
        """
        Determine risk level based on disease type and confidence
        
        Args:
            disease: disease name
            confidence: confidence percentage
            
        Returns:
            str: risk level (LOW, MEDIUM, HIGH, CRITICAL, UNCERTAIN)
        """
        risk_mapping = {
            "Healthy": "LOW",
            "Flu": "LOW",
            "Common Cold": "LOW",
            "Cough": "LOW",
            "Fatigue": "LOW",
            "Food Poisoning": "MEDIUM",
            "Bronchitis": "MEDIUM",
            "Malaria": "HIGH",
            "Typhoid": "HIGH",
            "Pneumonia": "CRITICAL",
            "COVID19": "CRITICAL",
        }
        
        risk_level = risk_mapping.get(disease, "MEDIUM")
        
        # If confidence is very low (<40%), indicate uncertainty
        if confidence < 40:
            risk_level = "UNCERTAIN"
        
        return risk_level
    
    def get_symptoms(self):
        """Get list of available symptoms"""
        return self.available_symptoms
    
    def parse_symptoms_from_text(self, symptoms_text):
        """
        Parse symptoms from comma-separated text using fuzzy matching
        Matches user input to actual symptom names in the model using string similarity
        
        Args:
            symptoms_text: "fever, body pain, headache"
            
        Returns:
            dict: {symptom: 1/0 for each available symptom}
        """
        if not symptoms_text:
            return {}
        
        # Parse input - split by comma and clean up
        entered = [s.strip().lower() for s in symptoms_text.split(",")]
        
        logger.info(f"Parsing symptoms from input: {entered}")
        
        # Build list of matched symptom names
        matched_symptom_names = set()
        
        # For each user-entered symptom, find the best match in available symptoms
        for user_symptom in entered:
            if len(user_symptom) < 2:
                continue  # Skip very short inputs
            
            # Use fuzzy matching to find close matches
            # get_close_matches returns list of best matches with similarity score
            close_matches = get_close_matches(
                user_symptom,
                self.available_symptoms,
                n=1,  
                cutoff=0.6  
            )
            
            if close_matches:
                matched_name = close_matches[0]
                matched_symptom_names.add(matched_name)
                logger.info(f"  '{user_symptom}' → matched to '{matched_name}'")
            else:
                logger.info(f"  '{user_symptom}' → no match found")
        
        # Create result dictionary
        result = {}
        for symptom in self.available_symptoms:
            result[symptom] = 1 if symptom in matched_symptom_names else 0
        
        logger.info(f"Matched {len(matched_symptom_names)} symptoms: {matched_symptom_names}")
        
        return result

# Global engine instance
diagnosis_engine = None

def init_engine(app):
    """Initialize the diagnos engine with Flask app context"""
    global diagnosis_engine
    model_path = app.config.get('MODEL_PATH')
    diagnosis_engine = DiagnosisEngine(model_path)
    return diagnosis_engine

def get_engine():
    """Get the diagnosis engine"""
    return diagnosis_engine

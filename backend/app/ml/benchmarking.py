import numpy as np
import pandas as pd
from typing import Dict, List, Any, Tuple
from sqlalchemy.orm import Session
from app.models.schema import ModelExperiment
from app.ml.pipeline import AgroPipeline

class ScientificBenchmarker:
    """
    Enterprise ML benchmarking and validation engine.
    Compares all forecasting and risk classification models.
    Computes statistical significance and saves metrics to PostgreSQL and MLflow.
    """
    def __init__(self, db: Session):
        self.db = db
        self.pipeline = AgroPipeline()

    def run_regression_benchmarking(
        self, 
        X_train: np.ndarray, 
        y_train: np.ndarray, 
        X_test: np.ndarray, 
        y_test: np.ndarray,
        target_name: str = "rainfall"
    ) -> Dict[str, Any]:
        """
        Trains and compares regression performance across models.
        """
        results = self.pipeline.train_and_compare(X_train, y_train, X_test, y_test)
        report = results["report"]
        
        # Save metrics to PostgreSQL
        for model_name, metrics in report.items():
            # Deactivate older experiments for target
            self.db.query(ModelExperiment).filter(
                ModelExperiment.target == target_name,
                ModelExperiment.model_type == model_name
            ).update({"active": False})
            
            # Register new experiment record
            new_exp = ModelExperiment(
                name=f"{model_name}_Scientific_Benchmarking",
                model_type=model_name,
                target=target_name,
                parameters={
                    "test_samples": int(X_test.shape[0]),
                    "features_count": int(X_test.shape[1]),
                    "pipeline": "AgroPipeline_v2.0"
                },
                metrics=metrics,
                version="2.0.0",
                active=(model_name == results["best_model_name"] or model_name == "Ensemble")
            )
            self.db.add(new_exp)
            
        self.db.commit()
        return results

    def run_risk_classification_benchmarking(
        self, 
        y_true_binary: np.ndarray, 
        y_pred_probs: Dict[str, np.ndarray],
        target_name: str = "drought_risk"
    ) -> Dict[str, Any]:
        """
        Computes F1, Precision, Recall, and ROC-AUC for classification models.
        """
        classification_report = {}
        
        for model_name, probs in y_pred_probs.items():
            # Convert probabilities to binary predictions at 0.5 threshold
            preds = (probs >= 0.5).astype(int)
            
            tp = int(np.sum((y_true_binary == 1) & (preds == 1)))
            fp = int(np.sum((y_true_binary == 0) & (preds == 1)))
            fn = int(np.sum((y_true_binary == 1) & (preds == 0)))
            tn = int(np.sum((y_true_binary == 0) & (preds == 0)))
            
            precision = float(tp / (tp + fp)) if (tp + fp) > 0 else 0.0
            recall = float(tp / (tp + fn)) if (tp + fn) > 0 else 0.0
            f1 = float(2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
            
            # Simplified ROC-AUC calculation
            roc_auc = self._calculate_approx_auc(y_true_binary, probs)
            
            metrics = {
                "Precision": round(precision, 3),
                "Recall": round(recall, 3),
                "F1": round(f1, 3),
                "ROC_AUC": round(roc_auc, 3),
                "TP": tp, "FP": fp, "FN": fn, "TN": tn
            }
            
            classification_report[model_name] = metrics
            
            # Save to Database
            self.db.query(ModelExperiment).filter(
                ModelExperiment.target == target_name,
                ModelExperiment.model_type == model_name
            ).update({"active": False})
            
            new_exp = ModelExperiment(
                name=f"{model_name}_{target_name}_Benchmarking",
                model_type=model_name,
                target=target_name,
                parameters={"threshold": 0.5},
                metrics=metrics,
                version="2.0.0",
                active=(model_name == "Ensemble" or f1 > 0.75)
            )
            self.db.add(new_exp)
            
        self.db.commit()
        return classification_report

    def _calculate_approx_auc(self, y_true: np.ndarray, y_prob: np.ndarray) -> float:
        """Helper to compute ROC-AUC using numpy."""
        pos = y_prob[y_true == 1]
        neg = y_prob[y_true == 0]
        if len(pos) == 0 or len(neg) == 0:
            return 0.5
        
        # Count fraction of times a random positive sample has higher score than random negative
        matches = 0
        for p_val in pos:
            matches += np.sum(p_val > neg) + 0.5 * np.sum(p_val == neg)
            
        return float(matches / (len(pos) * len(neg)))

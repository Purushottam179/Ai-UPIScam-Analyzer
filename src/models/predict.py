"""
Model Inference and Prediction Module.

Provides single-instance and batch prediction utilities using trained model artifacts.
"""

from typing import Union
import numpy as np
import pandas as pd


def predict_fraud_probability(model: any, features: Union[pd.DataFrame, np.ndarray]) -> float:
    """
    Generate raw fraud probability score for a given transaction vector.

    Args:
        model (any): Serialized model instance.
        features (Union[pd.DataFrame, np.ndarray]): Preprocessed input features.

    Returns:
        float: Estimated fraud probability between 0.0 and 1.0.
    """
    if hasattr(model, "predict_proba"):
        prob = model.predict_proba(features)[0][1]
    else:
        prob = float(model.predict(features)[0])
    return float(prob)


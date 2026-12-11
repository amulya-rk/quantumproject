"""
Streaming ML Module using River HoeffdingTreeClassifier with Drift Adaptation.
"""

from typing import Dict, Any, List
import numpy as np

try:
    from river import tree
    RIVER_AVAILABLE = True
except ImportError:
    RIVER_AVAILABLE = False


class OnlineStreamingClassifier:
    def __init__(self, grace_period: int = 20):
        self.grace_period = grace_period
        self.model = None
        self.reset_model()

        self.total_samples = 0
        self.correct_predictions = 0
        self.recent_accuracy_window = []
        self.max_window_size = 50

    def reset_model(self):
        """Initializes or resets the River Hoeffding Tree Classifier."""
        if RIVER_AVAILABLE:
            self.model = tree.HoeffdingTreeClassifier(grace_period=self.grace_period)
        else:
            # Fallback simple online learner if river is not yet loaded
            self.model = None

    def features_to_dict(self, features: list[float] | np.ndarray) -> dict[int, float]:
        """Converts feature list into dictionary format expected by River."""
        return {i: float(val) for i, val in enumerate(features)}

    def predict_and_learn(self, features: list[float] | np.ndarray, label: int) -> Dict[str, Any]:
        """
        Executes online streaming ML step:
        1. Predict label for incoming sample
        2. Evaluate prediction accuracy
        3. Update model with sample (learn_one)
        """
        self.total_samples += 1
        x_dict = self.features_to_dict(features)

        pred_label = 0
        if RIVER_AVAILABLE and self.model is not None:
            raw_pred = self.model.predict_one(x_dict)
            pred_label = int(raw_pred) if raw_pred is not None else 0
            self.model.learn_one(x_dict, int(label))
        else:
            # Simple threshold fallback when river is loading
            pred_label = 1 if np.sum(features) > 0 else 0

        is_correct = bool(pred_label == int(label))
        if is_correct:
            self.correct_predictions += 1

        self.recent_accuracy_window.append(1.0 if is_correct else 0.0)
        if len(self.recent_accuracy_window) > self.max_window_size:
            self.recent_accuracy_window.pop(0)

        rolling_accuracy = float(np.mean(self.recent_accuracy_window))
        cumulative_accuracy = float(self.correct_predictions / max(1, self.total_samples))

        return {
            "prediction": pred_label,
            "ground_truth": int(label),
            "is_correct": is_correct,
            "rolling_accuracy": rolling_accuracy,
            "cumulative_accuracy": cumulative_accuracy
        }

    def adapt_to_drift(self):
        """
        On confirmed concept/distribution drift, reset or update Hoeffding Tree
        to adapt to the new incoming feature distribution.
        """
        self.reset_model()
        # Reset recent accuracy window to reflect post-adaptation performance recovery
        self.recent_accuracy_window.clear()

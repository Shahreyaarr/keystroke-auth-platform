"""
Keystroke Dynamics ML Engine
Core biometric authentication technology
"""

import numpy as np
import json
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from collections import defaultdict
import pickle
import base64

from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

logger = logging.getLogger(__name__)


@dataclass
class KeystrokeEvent:
    """Single keystroke event"""
    key: str
    timestamp: float  # milliseconds
    event_type: str   # "keydown" or "keyup"
    pressure: Optional[float] = None  # for mobile
    touch_size: Optional[float] = None  # for mobile


@dataclass
class KeystrokeFeatures:
    """Extracted keystroke features"""
    # Dwell times (key press duration)
    dwell_times: Dict[str, List[float]]
    
    # Flight times (time between key release and next press)
    flight_times: List[float]
    
    # Digraphs (two-key sequences)
    digraph_times: Dict[str, List[float]]
    
    # Trigraphs (three-key sequences)
    trigraph_times: Dict[str, List[float]]
    
    # Overall statistics
    total_time: float
    typing_speed: float  # keys per minute
    error_rate: float
    
    def to_vector(self) -> np.ndarray:
        """Convert features to numerical vector"""
        features = []
        
        # Average dwell times
        avg_dwell = np.mean([np.mean(v) for v in self.dwell_times.values()]) if self.dwell_times else 0
        std_dwell = np.std([np.mean(v) for v in self.dwell_times.values()]) if self.dwell_times else 0
        features.extend([avg_dwell, std_dwell])
        
        # Average flight times
        avg_flight = np.mean(self.flight_times) if self.flight_times else 0
        std_flight = np.std(self.flight_times) if self.flight_times else 0
        features.extend([avg_flight, std_flight])
        
        # Average digraph times
        avg_digraph = np.mean([np.mean(v) for v in self.digraph_times.values()]) if self.digraph_times else 0
        std_digraph = np.std([np.mean(v) for v in self.digraph_times.values()]) if self.digraph_times else 0
        features.extend([avg_digraph, std_digraph])
        
        # Average trigraph times
        avg_trigraph = np.mean([np.mean(v) for v in self.trigraph_times.values()]) if self.trigraph_times else 0
        std_trigraph = np.std([np.mean(v) for v in self.trigraph_times.values()]) if self.trigraph_times else 0
        features.extend([avg_trigraph, std_trigraph])
        
        # Overall statistics
        features.extend([
            self.total_time,
            self.typing_speed,
            self.error_rate
        ])
        
        return np.array(features)


class KeystrokeProcessor:
    """Process raw keystroke data into features"""
    
    @staticmethod
    def parse_events(raw_data: List[Dict]) -> List[KeystrokeEvent]:
        """Parse raw keystroke events"""
        events = []
        for event in raw_data:
            events.append(KeystrokeEvent(
                key=event.get("key", ""),
                timestamp=float(event.get("timestamp", 0)),
                event_type=event.get("type", "keydown"),
                pressure=event.get("pressure"),
                touch_size=event.get("touchSize")
            ))
        return events
    
    @staticmethod
    def extract_features(events: List[KeystrokeEvent]) -> KeystrokeFeatures:
        """Extract features from keystroke events"""
        if not events:
            return KeystrokeFeatures({}, [], {}, {}, 0, 0, 0)
        
        # Sort by timestamp
        events = sorted(events, key=lambda e: e.timestamp)
        
        # Calculate dwell times
        dwell_times = defaultdict(list)
        key_press_times = {}
        
        for event in events:
            if event.event_type == "keydown":
                key_press_times[event.key] = event.timestamp
            elif event.event_type == "keyup":
                if event.key in key_press_times:
                    dwell = event.timestamp - key_press_times[event.key]
                    dwell_times[event.key].append(dwell)
                    del key_press_times[event.key]
        
        # Calculate flight times
        flight_times = []
        keyup_events = [e for e in events if e.event_type == "keyup"]
        keydown_events = [e for e in events if e.event_type == "keydown"]
        
        for i in range(len(keyup_events) - 1):
            flight = keydown_events[i + 1].timestamp - keyup_events[i].timestamp
            if flight > 0:  # Only positive flight times
                flight_times.append(flight)
        
        # Calculate digraphs (2-key sequences)
        digraph_times = defaultdict(list)
        keydowns = [e for e in events if e.event_type == "keydown"]
        for i in range(len(keydowns) - 1):
            digraph = keydowns[i].key + keydowns[i + 1].key
            time_diff = keydowns[i + 1].timestamp - keydowns[i].timestamp
            if time_diff > 0:
                digraph_times[digraph].append(time_diff)
        
        # Calculate trigraphs (3-key sequences)
        trigraph_times = defaultdict(list)
        for i in range(len(keydowns) - 2):
            trigraph = keydowns[i].key + keydowns[i + 1].key + keydowns[i + 2].key
            time_diff = keydowns[i + 2].timestamp - keydowns[i].timestamp
            if time_diff > 0:
                trigraph_times[trigraph].append(time_diff)
        
        # Overall statistics
        total_time = events[-1].timestamp - events[0].timestamp if len(events) > 1 else 0
        typing_speed = (len(keydowns) / total_time * 60000) if total_time > 0 else 0  # keys per minute
        
        # Error rate (approximate based on backspace usage)
        backspaces = sum(1 for e in events if e.key in ["Backspace", "Delete"])
        error_rate = backspaces / len(keydowns) if keydowns else 0
        
        return KeystrokeFeatures(
            dwell_times=dict(dwell_times),
            flight_times=flight_times,
            digraph_times=dict(digraph_times),
            trigraph_times=dict(trigraph_times),
            total_time=total_time,
            typing_speed=typing_speed,
            error_rate=error_rate
        )


class KeystrokeAuthEngine:
    """
    Keystroke Dynamics Authentication Engine
    Uses Random Forest for biometric matching
    """
    
    def __init__(self):
        self.processor = KeystrokeProcessor()
        self.scaler = StandardScaler()
        self.model = None
        self.is_trained = False
        
    def create_template(self, samples: List[List[Dict]]) -> Dict[str, Any]:
        """
        Create a biometric template from multiple samples
        
        Args:
            samples: List of keystroke event lists (multiple enrollments)
            
        Returns:
            Template data dictionary
        """
        if len(samples) < 3:
            raise ValueError("At least 3 samples required for enrollment")
        
        # Extract features from all samples
        all_features = []
        for sample in samples:
            events = self.processor.parse_events(sample)
            features = self.processor.extract_features(events)
            all_features.append(features.to_vector())
        
        # Calculate mean and std for each feature
        feature_matrix = np.array(all_features)
        template_mean = np.mean(feature_matrix, axis=0)
        template_std = np.std(feature_matrix, axis=0)
        
        # Store template
        template = {
            "mean": template_mean.tolist(),
            "std": template_std.tolist(),
            "sample_count": len(samples),
            "feature_count": len(template_mean),
            "version": "1.0.0"
        }
        
        logger.info(f"Created template with {len(samples)} samples, {len(template_mean)} features")
        return template
    
    def verify(self, template: Dict[str, Any], attempt: List[Dict], 
               threshold: float = 0.75) -> Dict[str, Any]:
        """
        Verify keystroke pattern against template
        
        Args:
            template: Stored biometric template
            attempt: Current keystroke attempt
            threshold: Similarity threshold (0-1)
            
        Returns:
            Verification result with score and match status
        """
        try:
            # Parse attempt
            events = self.processor.parse_events(attempt)
            attempt_features = self.processor.extract_features(events)
            attempt_vector = attempt_features.to_vector()
            
            # Get template data
            template_mean = np.array(template["mean"])
            template_std = np.array(template["std"])
            
            # Calculate similarity using weighted Euclidean distance
            # Normalize by template std to account for natural variation
            std_safe = np.where(template_std == 0, 1, template_std)
            normalized_diff = np.abs(attempt_vector - template_mean) / std_safe
            
            # Calculate similarity score (inverse of distance)
            # Use sigmoid to map to 0-1 range
            distance = np.mean(normalized_diff)
            similarity = 1 / (1 + np.exp(distance - 2))  # Sigmoid-like
            
            # Adjust score based on feature consistency
            consistency_bonus = 0.05 if template.get("sample_count", 0) >= 5 else 0
            final_score = min(1.0, similarity + consistency_bonus)
            
            # Determine match
            is_match = final_score >= threshold
            
            # Calculate confidence based on sample count and score distance from threshold
            confidence_margin = abs(final_score - threshold)
            confidence = min(1.0, confidence_margin * 2 + 0.5)
            
            result = {
                "success": True,
                "is_match": is_match,
                "score": round(float(final_score), 4),
                "threshold": threshold,
                "confidence": round(float(confidence), 4),
                "distance": round(float(distance), 4),
                "features_used": len(attempt_vector)
            }
            
            logger.info(f"Verification result: match={is_match}, score={final_score:.4f}")
            return result
            
        except Exception as e:
            logger.error(f"Verification error: {e}")
            return {
                "success": False,
                "error": str(e),
                "is_match": False,
                "score": 0.0
            }
    
    def update_template(self, template: Dict[str, Any], 
                        new_sample: List[Dict],
                        max_samples: int = 10) -> Dict[str, Any]:
        """
        Update template with new sample (adaptive learning)
        
        Args:
            template: Existing template
            new_sample: New keystroke sample
            max_samples: Maximum samples to maintain
            
        Returns:
            Updated template
        """
        try:
            # Extract features from new sample
            events = self.processor.parse_events(new_sample)
            new_features = self.processor.extract_features(events)
            new_vector = new_features.to_vector()
            
            # Get current template data
            current_mean = np.array(template["mean"])
            current_std = np.array(template["std"])
            sample_count = template.get("sample_count", 1)
            
            # Update using incremental mean formula
            new_count = min(sample_count + 1, max_samples)
            alpha = 1.0 / new_count  # Learning rate
            
            updated_mean = current_mean * (1 - alpha) + new_vector * alpha
            
            # Update std (simplified)
            updated_std = np.sqrt(
                (1 - alpha) * (current_std ** 2) + 
                alpha * ((new_vector - updated_mean) ** 2)
            )
            
            updated_template = {
                "mean": updated_mean.tolist(),
                "std": updated_std.tolist(),
                "sample_count": new_count,
                "feature_count": len(updated_mean),
                "version": template.get("version", "1.0.0"),
                "last_updated": json.dumps({})
            }
            
            logger.info(f"Updated template with new sample, count={new_count}")
            return updated_template
            
        except Exception as e:
            logger.error(f"Template update error: {e}")
            return template
    
    def calculate_risk_score(self, verification_result: Dict[str, Any],
                            context: Dict[str, Any]) -> float:
        """
        Calculate risk score based on verification and context
        
        Returns:
            Risk score (0-1, higher is riskier)
        """
        risk_factors = []
        
        # Base risk from keystroke score
        keystroke_score = verification_result.get("score", 0)
        if keystroke_score < 0.5:
            risk_factors.append(0.4)
        elif keystroke_score < 0.75:
            risk_factors.append(0.2)
        
        # Check for unusual timing
        if context.get("time_since_last_login", 0) > 86400 * 30:  # 30 days
            risk_factors.append(0.15)
        
        # Check for new device
        if context.get("is_new_device", False):
            risk_factors.append(0.2)
        
        # Check for new location
        if context.get("is_new_location", False):
            risk_factors.append(0.15)
        
        # Check for suspicious IP
        if context.get("is_suspicious_ip", False):
            risk_factors.append(0.3)
        
        # Combine risk factors (using max for conservative estimate)
        total_risk = min(1.0, max(risk_factors) if risk_factors else 0.1)
        
        return round(total_risk, 4)


# Global engine instance
keystroke_engine = KeystrokeAuthEngine()


def get_keystroke_engine() -> KeystrokeAuthEngine:
    """Get keystroke engine instance"""
    return keystroke_engine

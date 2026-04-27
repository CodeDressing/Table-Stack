"""
Machine Learning model for sales prediction
"""

import numpy as np
import pickle
import os
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score, mean_absolute_error
from config import MODELS_DIR, MODEL_TRAINING_SAMPLES, MODEL_RANDOM_STATE


class SalesPredictor:
    """Sales prediction model"""

    def __init__(self):
        self.model = None
        self.scaler = None
        os.makedirs(MODELS_DIR, exist_ok=True)
        self.load_or_train()

    def load_or_train(self):
        """Load existing model or train new one"""
        model_path = os.path.join(MODELS_DIR, 'sales_model.pkl')
        scaler_path = os.path.join(MODELS_DIR, 'scaler.pkl')

        if os.path.exists(model_path) and os.path.exists(scaler_path):
            try:
                with open(model_path, 'rb') as f:
                    self.model = pickle.load(f)
                with open(scaler_path, 'rb') as f:
                    self.scaler = pickle.load(f)
                print("✅ Model loaded from disk")
                return
            except:
                print("Could not load model, training new...")

        self.train_model()

    def generate_training_data(self, n_samples=5000):
        """Generate synthetic training data"""
        np.random.seed(42)

        # Features
        food_sales = np.random.uniform(200, 800, n_samples)
        beer_sales = np.random.uniform(30, 150, n_samples)
        liquor_sales = np.random.uniform(20, 100, n_samples)
        wine_sales = np.random.uniform(50, 200, n_samples)
        transactions = np.random.randint(5, 35, n_samples)
        guests = np.random.randint(10, 50, n_samples)
        temperature = np.random.uniform(30, 95, n_samples)

        # Target
        total_sales = food_sales + beer_sales + liquor_sales + wine_sales
        actual_sales = total_sales + (temperature - 70) * 5 + np.random.normal(0, 50, n_samples)

        X = np.column_stack([food_sales, beer_sales, liquor_sales, wine_sales,
                             transactions, guests, temperature])
        y = actual_sales

        return X, y

    def train_model(self):
        """Train the prediction model"""
        print("Training sales prediction model...")

        X, y = self.generate_training_data()

        self.scaler = StandardScaler()
        X_scaled = self.scaler.fit_transform(X)

        X_train, X_test, y_train, y_test = train_test_split(X_scaled, y, test_size=0.2, random_state=42)

        self.model = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
        self.model.fit(X_train, y_train)

        y_pred = self.model.predict(X_test)
        r2 = r2_score(y_test, y_pred)
        mae = mean_absolute_error(y_test, y_pred)

        print(f"✅ Model trained - R²: {r2:.4f}, MAE: ${mae:.2f}")

        # Save model
        with open(os.path.join(MODELS_DIR, 'sales_model.pkl'), 'wb') as f:
            pickle.dump(self.model, f)
        with open(os.path.join(MODELS_DIR, 'scaler.pkl'), 'wb') as f:
            pickle.dump(self.scaler, f)

    def predict(self, food, beer, liquor, wine, transactions, guests, temperature):
        """Make sales prediction"""
        features = np.array([[food, beer, liquor, wine, transactions, guests, temperature]])
        features_scaled = self.scaler.transform(features)
        prediction = self.model.predict(features_scaled)[0]
        return max(prediction, 0)
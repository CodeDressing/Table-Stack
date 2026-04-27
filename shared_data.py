"""
Shared Data Module - Connects Sales Prediction and Schedule Maker
Stores and shares predictions between modules
"""

import json
import os
from datetime import datetime, timedelta


class SharedDataManager:
    """Manages shared data between modules"""

    def __init__(self):
        self.data_dir = os.path.join(os.path.dirname(__file__), 'data')
        os.makedirs(self.data_dir, exist_ok=True)
        self.predictions_file = os.path.join(self.data_dir, 'predictions.json')
        self.staffing_file = os.path.join(self.data_dir, 'staffing_needs.json')

    def save_predictions(self, predictions):
        """Save sales predictions for sharing"""
        data = {
            'generated_at': datetime.now().isoformat(),
            'predictions': predictions,
            'week_start': predictions.get('week_start', ''),
            'week_end': predictions.get('week_end', '')
        }
        with open(self.predictions_file, 'w') as f:
            json.dump(data, f, indent=2)
        return True

    def load_predictions(self):
        """Load saved predictions"""
        if os.path.exists(self.predictions_file):
            with open(self.predictions_file, 'r') as f:
                return json.load(f)
        return None

    def save_staffing_needs(self, staffing_needs):
        """Save staffing needs for analytics"""
        data = {
            'generated_at': datetime.now().isoformat(),
            'staffing_needs': staffing_needs
        }
        with open(self.staffing_file, 'w') as f:
            json.dump(data, f, indent=2)
        return True

    def get_staffing_recommendations(self, predicted_sales):
        """Convert sales predictions to staffing recommendations"""
        recommendations = {}

        for day, sales_amount in predicted_sales.items():
            if day in ['week_start', 'week_end', 'generated_at']:
                continue

            if sales_amount > 2000:
                recommendations[day] = {
                    'level': 'HIGH',
                    'servers': 5,
                    'bartenders': 3,
                    'kitchen_staff': 4,
                    'bussers': 2,
                    'hosts': 2,
                    'dishwashers': 2,
                    'total_staff': 18,
                    'reason': f'Expected sales ${sales_amount:,.0f} - Peak volume'
                }
            elif sales_amount > 1200:
                recommendations[day] = {
                    'level': 'MEDIUM',
                    'servers': 3,
                    'bartenders': 2,
                    'kitchen_staff': 3,
                    'bussers': 1,
                    'hosts': 1,
                    'dishwashers': 1,
                    'total_staff': 11,
                    'reason': f'Expected sales ${sales_amount:,.0f} - Normal volume'
                }
            else:
                recommendations[day] = {
                    'level': 'LOW',
                    'servers': 2,
                    'bartenders': 1,
                    'kitchen_staff': 2,
                    'bussers': 1,
                    'hosts': 1,
                    'dishwashers': 1,
                    'total_staff': 8,
                    'reason': f'Expected sales ${sales_amount:,.0f} - Low volume'
                }

        return recommendations


# Global instance
shared_data = SharedDataManager()


class SmartStaffingEngine:
    """Intelligent staffing engine based on sales predictions"""

    def __init__(self):
        self.shared = shared_data

    def get_optimal_staffing(self, predicted_sales):
        """Get optimal staffing levels based on predictions"""
        return self.shared.get_staffing_recommendations(predicted_sales)

    def calculate_labor_cost(self, staffing_needs, hourly_rates):
        """Calculate projected labor cost based on staffing needs"""
        total_cost = 0
        breakdown = {}

        for day, needs in staffing_needs.items():
            day_cost = 0
            day_breakdown = {}

            for role, count in needs.items():
                if role in hourly_rates and role not in ['level', 'reason', 'total_staff']:
                    rate = hourly_rates[role]
                    hours = 8
                    role_cost = count * rate * hours
                    day_cost += role_cost
                    day_breakdown[role] = role_cost

            total_cost += day_cost
            breakdown[day] = {
                'total': day_cost,
                'breakdown': day_breakdown
            }

        return {
            'weekly_total': total_cost,
            'daily_breakdown': breakdown,
            'average_daily': total_cost / 7
        }
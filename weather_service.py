"""
Weather service for fetching real-time weather data
"""

import requests
from datetime import datetime
import numpy as np
from config import OPENWEATHER_API_KEY, LOCATION_CITY, LOCATION_STATE, LOCATION_COUNTRY


class WeatherService:
    """Handles weather data fetching"""

    def __init__(self):
        self.api_key = OPENWEATHER_API_KEY
        self.has_api_key = self.api_key and self.api_key != "YOUR_API_KEY_HERE"

        if not self.has_api_key:
            print("⚠️ Using simulated weather (no API key)")

    def get_weather(self, date_str=None, shift=None):
        """Get weather data"""
        if not self.has_api_key:
            return self._get_simulated_weather(date_str, shift)

        try:
            # Get coordinates for location
            geo_url = f"http://api.openweathermap.org/geo/1.0/direct?q={LOCATION_CITY},{LOCATION_STATE},{LOCATION_COUNTRY}&limit=1&appid={self.api_key}"
            geo_response = requests.get(geo_url, timeout=10)

            if geo_response.status_code == 200:
                geo_data = geo_response.json()
                if geo_data:
                    lat = geo_data[0]['lat']
                    lon = geo_data[0]['lon']

                    # Get current weather
                    weather_url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&units=imperial&appid={self.api_key}"
                    weather_response = requests.get(weather_url, timeout=10)

                    if weather_response.status_code == 200:
                        data = weather_response.json()
                        return {
                            'temp': data['main']['temp'],
                            'feels_like': data['main']['feels_like'],
                            'condition': data['weather'][0]['description'].capitalize(),
                            'humidity': data['main']['humidity'],
                            'wind_speed': data['wind']['speed'],
                            'source': 'Live'
                        }

            return self._get_simulated_weather(date_str, shift)

        except Exception as e:
            print(f"Weather API error: {e}")
            return self._get_simulated_weather(date_str, shift)

    def _get_simulated_weather(self, date_str=None, shift=None):
        """Fallback simulated weather"""
        if date_str:
            try:
                date_obj = datetime.strptime(date_str, '%Y-%m-%d')
                month = date_obj.month
            except:
                month = datetime.now().month
        else:
            month = datetime.now().month

        # Seasonal temperature
        if month in [12, 1, 2]:
            temp = np.random.uniform(20, 45)
            conditions = ['Snow', 'Cold', 'Cloudy']
        elif month in [3, 4, 5]:
            temp = np.random.uniform(45, 65)
            conditions = ['Rain', 'Cloudy', 'Sunny']
        elif month in [6, 7, 8]:
            temp = np.random.uniform(70, 95)
            conditions = ['Sunny', 'Hot', 'Humid']
        else:
            temp = np.random.uniform(50, 70)
            conditions = ['Cool', 'Windy', 'Cloudy']

        # Adjust for shift
        if shift == "PM" and month in [6, 7, 8]:
            temp -= 3

        return {
            'temp': temp,
            'feels_like': temp - 2,
            'condition': np.random.choice(conditions),
            'humidity': np.random.randint(40, 85),
            'wind_speed': np.random.uniform(0, 20),
            'source': 'Simulated'
        }
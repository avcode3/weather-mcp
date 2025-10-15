
from dotenv import load_dotenv
import requests
import os   
import json
from datetime import datetime
from pathlib import Path
from typing import Any

# load .env
load_dotenv()

ENDPOINT = "https://api.weatherapi.com/v1/forecast.json?key={api_key}&q={postal_code}&days=3"

class WeatherManager:
    def __init__(self):
        self.data_dir = Path("data")
        self.data_dir.mkdir(exist_ok=True)
        self.weather_file = self.data_dir / "weather.json"

    def load_weather(self) -> list[dict]:
        if self.weather_file.exists():
            return json.loads(self.weather_file.read_text()) 
        return []

    def save_weather(self, weathers: list[dict]):
        self.weather_file.write_text(json.dumps(weathers, indent=2))

    def get_data(self, postal_code: str) -> dict:
        """Fetch 3-day weather forecast for the given postal code"""
        try:
            resp = requests.get(ENDPOINT.format(api_key=os.getenv("WEATHER_API"), postal_code=postal_code))
            resp.raise_for_status()
            data = resp.json()

            final_json = {
                'postal_code': postal_code,
                'location': {
                    'name': data['location']['name'],
                    'region': data['location']['region'],
                    'country': data['location']['country'],
                    'timezone': data['location']['tz_id']
                },
                'current': {
                    'temp_c': data['current']['temp_c'],
                    'temp_f': data['current']['temp_f'],
                    'humidity': data['current']['humidity'],
                    'condition': data['current']['condition']['text'],
                    'wind_kph': data['current']['wind_kph'],
                    'wind_mph': data['current']['wind_mph'],
                    'feels_like_c': data['current']['feelslike_c'],
                    'feels_like_f': data['current']['feelslike_f']
                },
                'forecast': []
            }

            # Process 3-day forecast
            for forecast_day in data['forecast']['forecastday']:
                day_data = {
                    'date': forecast_day['date'],
                    'max_temp_c': forecast_day['day']['maxtemp_c'],
                    'max_temp_f': forecast_day['day']['maxtemp_f'],
                    'min_temp_c': forecast_day['day']['mintemp_c'],
                    'min_temp_f': forecast_day['day']['mintemp_f'],
                    'avg_temp_c': forecast_day['day']['avgtemp_c'],
                    'avg_temp_f': forecast_day['day']['avgtemp_f'],
                    'condition': forecast_day['day']['condition']['text'],
                    'max_wind_kph': forecast_day['day']['maxwind_kph'],
                    'max_wind_mph': forecast_day['day']['maxwind_mph'],
                    'avg_humidity': forecast_day['day']['avghumidity'],
                    'chance_of_rain': forecast_day['day']['daily_chance_of_rain'],
                    'chance_of_snow': forecast_day['day']['daily_chance_of_snow'],
                    'sunrise': forecast_day['astro']['sunrise'],
                    'sunset': forecast_day['astro']['sunset']
                }
                final_json['forecast'].append(day_data)

            # Save to file
            self._save_to_file(final_json)

            return final_json

        except requests.exceptions.RequestException as e:
            return {
                'error': f'Failed to fetch weather data: {str(e)}',
                'postal_code': postal_code
            }

    def _save_to_file(self, weather_data: dict):
        """Save weather data to file with timestamp"""
        weathers = self.load_weather()

        # Add timestamp
        weather_data['timestamp'] = datetime.now().isoformat()

        # Check if postal code already exists and update, otherwise append
        postal_code = weather_data.get('postal_code')
        existing_index = next((i for i, w in enumerate(weathers) if w.get('postal_code') == postal_code), None)

        if existing_index is not None:
            weathers[existing_index] = weather_data
        else:
            weathers.append(weather_data)

        self.save_weather(weathers)

    def get_status(self) -> dict:
        """Get status of saved weather data"""
        weathers = self.load_weather()
        return {
            'total_locations': len(weathers),
            'locations': [
                {
                    'postal_code': w.get('postal_code'),
                    'location': w.get('location', {}).get('name'),
                    'last_updated': w.get('timestamp')
                }
                for w in weathers
            ]
        }

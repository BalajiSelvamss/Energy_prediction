import numpy as np
import pandas as pd
import requests
import matplotlib.pyplot as plt
from datetime import datetime
from datetime import time as dt_time

# Function to fetch forecast weather data from OpenWeatherMap API (5-day forecast)
def fetch_forecast_data(api_key, lat, lon):
    url = f"http://api.openweathermap.org/data/2.5/forecast?lat={lat}&lon={lon}&appid={api_key}&units=metric"
    print("Fetching data from:", url)  # Debugging line
    response = requests.get(url)
    
    if response.status_code == 200:
        data = response.json()
        forecast_list = []
        for entry in data['list']:
            forecast = {
                'dt_txt': entry['dt_txt'],  # timestamp of forecast
                'Temperature': entry['main']['temp'],
                'Wind_Speed': entry['wind']['speed'],
                'Solar_Irradiance': max(100 - entry['clouds']['all'], 1),  # Assuming 100% cloud coverage means no irradiance
                'Humidity': entry['main']['humidity']
            }
            forecast_list.append(forecast)
        return pd.DataFrame(forecast_list)
    else:
        print(f"Failed to fetch forecast data: {response.status_code} - {response.text}")
        return None

# Solar power prediction function
def predict_solar_power(solar_irradiance, area, efficiency):
    return solar_irradiance * area * efficiency

# Wind power prediction function
def predict_wind_power(wind_speed, area, air_density, efficiency):
    return 0.5 * air_density * area * (wind_speed ** 3) * efficiency

# Function to get geolocation from city name
def get_lat_lon(api_key, city):
    url = f"https://api.opencagedata.com/geocode/v1/json?q={city}&key={api_key}"
    response = requests.get(url)
    if response.status_code == 200:
        data = response.json()
        if data['results']:
            lat = data['results'][0]['geometry']['lat']
            lon = data['results'][0]['geometry']['lng']
            return lat, lon
    return None, None

# User input for location
CITY = input("Enter the city name: ")
API_KEY = 'ca92b75904409e3f7fd53512bbc92fad'  # Your OpenWeatherMap API Key
GEOCODE_KEY = 'ebb40caae68c49f7bab5e7e257a870be'  # Your OpenCage Geocoding API Key

# Fetch latitude and longitude
LAT, LON = get_lat_lon(GEOCODE_KEY, CITY)
if LAT is None or LON is None:
    print("Could not fetch latitude and longitude for the city. Exiting.")
    exit()

# Ask user for prediction type
prediction_type = input("Do you want to predict solar or wind power? (Enter 'solar' or 'wind'): ").lower()

if prediction_type == 'solar':
    # Solar panel parameters
    SOLAR_PANEL_AREA = float(input("Enter the area of a single solar panel (in square meters): "))
    SOLAR_PANEL_EFFICIENCY = float(input("Enter the efficiency of the solar panels (as a decimal): "))
    NUM_PANELS = int(input("Enter the number of solar panels: "))
    total_area = SOLAR_PANEL_AREA * NUM_PANELS
else:
    # Wind turbine parameters
    TURBINE_AREA = float(input("Enter the swept area of the wind turbine (in square meters): "))
    WIND_TURBINE_EFFICIENCY = float(input("Enter the efficiency of the wind turbine (as a decimal): "))
    AIR_DENSITY = 1.225  # Use standard air density for calculations

# Fetch future forecast weather data
forecast_weather_data = fetch_forecast_data(API_KEY, LAT, LON)

if forecast_weather_data is not None and not forecast_weather_data.empty:
    print("Forecast Weather Data (next 5 days, every 3 hours):")
    print(forecast_weather_data.head())

    # Filter the data to only include every 3rd entry (3-hour intervals)
    filtered_forecast_data = forecast_weather_data.iloc[::3].copy()  # Create a copy to avoid SettingWithCopyWarning

    if prediction_type == 'solar':
        # Predict solar power output for each filtered forecast entry
        filtered_forecast_data['Solar_Power'] = filtered_forecast_data['Solar_Irradiance'].apply(
            lambda x: predict_solar_power(x, total_area, SOLAR_PANEL_EFFICIENCY)
        )

        # Get daytime entries for solar power
        filtered_forecast_data['dt_txt'] = pd.to_datetime(filtered_forecast_data['dt_txt'])
        daytime_data = filtered_forecast_data[
            filtered_forecast_data['dt_txt'].dt.time.between(dt_time(6, 0), dt_time(18, 0))
        ]

        # Find maximum power output and corresponding time
        if not daytime_data.empty:
            max_solar_power = daytime_data['Solar_Power'].max()
            max_power_time = daytime_data.loc[daytime_data['Solar_Power'].idxmax(), 'dt_txt']

            # Suggestions for improvement
            if max_solar_power < 50:  # Example threshold for low output
                warning = "Warning: Predicted solar power output is quite low."
                suggestion = "Consider increasing your solar panel area or efficiency."

            print(f"Max Solar Power Output: {max_solar_power:.2f} W at {max_power_time.strftime('%Y-%m-%d %H:%M')}")
        else:
            print("No daytime data available for solar power prediction.")

    elif prediction_type == 'wind':
        # Predict wind power output for each filtered forecast entry
        filtered_forecast_data['Wind_Power'] = filtered_forecast_data['Wind_Speed'].apply(
            lambda x: predict_wind_power(x, TURBINE_AREA, AIR_DENSITY, WIND_TURBINE_EFFICIENCY)
        )

        # Find maximum power output and corresponding time
        max_wind_power = filtered_forecast_data['Wind_Power'].max()
        max_power_time = filtered_forecast_data.loc[filtered_forecast_data['Wind_Power'].idxmax(), 'dt_txt']

        # Suggestions for improvement
        if max_wind_power < 100:  # Example threshold for low output
            warning = "Warning: Predicted wind power output is quite low."
            suggestion = "Consider exploring more efficient turbine technologies or increasing turbine height."

        print(f"Max Wind Power Output: {max_wind_power:.2f} W at {max_power_time.strftime('%Y-%m-%d %H:%M')}")

    else:
        print("Invalid input. Please enter 'solar' or 'wind'.")
        exit()

    # Plotting
    plt.figure(figsize=(18, 12))

    # Subplot 1: Power Output
    plt.subplot(2, 1, 1)
    if prediction_type == 'solar':
        plt.plot(daytime_data['dt_txt'], daytime_data['Solar_Power'], label='Solar Power (W)', color='orange', marker='o')
        plt.title(f"Forecasted Solar Power Output in {CITY}")
        plt.ylabel('Power Output (W)')
        plt.annotate(f'Max Power: {max_solar_power:.2f} W\nTime: {max_power_time.strftime("%Y-%m-%d %H:%M")}',
                     xy=(max_power_time, max_solar_power), xytext=(max_power_time, max_solar_power + 10),
                     arrowprops=dict(facecolor='black', arrowstyle='->'))
    else:
        plt.plot(filtered_forecast_data['dt_txt'], filtered_forecast_data['Wind_Power'], label='Wind Power (W)', color='blue', marker='o')
        plt.title(f"Forecasted Wind Power Output in {CITY}")
        plt.ylabel('Power Output (W)')
        plt.annotate(f'Max Power: {max_wind_power:.2f} W\nTime: {max_power_time.strftime("%Y-%m-%d %H:%M")}',
                     xy=(max_power_time, max_wind_power), xytext=(max_power_time, max_wind_power + 10),
                     arrowprops=dict(facecolor='black', arrowstyle='->'))

    plt.xlabel('Date and Time')
    plt.xticks(rotation=45, ha='right')
    plt.legend()
    plt.tight_layout()

    # Subplot 2: Weather Conditions
    plt.subplot(2, 1, 2)
    plt.plot(filtered_forecast_data['dt_txt'], filtered_forecast_data['Temperature'], label='Temperature (°C)', color='red', marker='o')
    plt.plot(filtered_forecast_data['dt_txt'], filtered_forecast_data['Wind_Speed'], label='Wind Speed (m/s)', color='green', marker='o')
    plt.plot(filtered_forecast_data['dt_txt'], filtered_forecast_data['Solar_Irradiance'], label='Solar Irradiance (W/m²)', color='yellow', marker='o')
    plt.plot(filtered_forecast_data['dt_txt'], filtered_forecast_data['Humidity'], label='Humidity (%)', color='purple', marker='o')

    plt.title(f"Forecasted Weather Conditions in {CITY}")
    plt.xlabel('Date and Time')
    plt.ylabel('Weather Data')
    plt.xticks(rotation=45, ha='right')
    plt.legend()
    plt.tight_layout()

    # Show the plots
    plt.show()

    # Print warnings and suggestions if applicable
    if 'warning' in locals() and 'suggestion' in locals():
        print(warning)
        print(suggestion)

else:
    print("No forecast data available for the given location.")

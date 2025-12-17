# gtfs_server.py
from flask import Flask, jsonify
import requests
import time
import os

app = Flask(__name__)

# Read API key from environment variable (set later on Render)
API_KEY = os.environ.get("VALLEYMETRO_API_KEY", "")
GTFS_URL = f"https://mna.mecatran.com/utw/ws/gtfsfeed/realtime/valleymetro?apiKey={API_KEY}&asJson=true"

@app.route('/stop/<stop_id>')
def get_stop_arrivals(stop_id):
    try:
        response = requests.get(GTFS_URL, timeout=30)
        response.raise_for_status()
        data = response.json()

        arrivals = []
        current_time = int(time.time())

        for entity in data.get('entity', []):
            trip_update = entity.get('tripUpdate', {})
            trip_info = trip_update.get('trip', {})

            for stu in trip_update.get('stopTimeUpdate', []):
                if stu.get('stopId') == stop_id:
                    arrival_time = None
                    if 'arrival' in stu and 'time' in stu['arrival']:
                        arrival_time = int(stu['arrival']['time'])
                    elif 'departure' in stu and 'time' in stu['departure']:
                        arrival_time = int(stu['departure']['time'])

                    if arrival_time and arrival_time > current_time:
                        arrivals.append({
                            'arrival_time': arrival_time,
                            'minutes_until': (arrival_time - current_time) // 60,
                            'route_id': trip_info.get('routeId', 'Unknown'),
                            'trip_id': trip_info.get('tripId', 'Unknown')
                        })

        arrivals.sort(key=lambda x: x['arrival_time'])

        if not arrivals:
            return jsonify({
                'stop_id': stop_id,
                'next_arrival': None,
                'message': 'No upcoming buses found'
            }), 200

        next_bus = arrivals[0]
        return jsonify({
            'stop_id': stop_id,
            'next_arrival': next_bus['arrival_time'],
            'minutes_until': next_bus['minutes_until'],
            'route_id': next_bus['route_id'],
            'all_arrivals': arrivals[:5]
        }), 200

    except requests.exceptions.RequestException as e:
        return jsonify({'error': f'Failed to fetch GTFS feed: {str(e)}'}), 500
    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@app.route('/health')
def health():
    return jsonify({'status': 'ok'}), 200

if __name__ == '__main__':
    # Render provides port via environment variable
    port = int(os.environ.get("PORT", 5000))
    print(f"Starting on port {port}")
    app.run(host='0.0.0.0', port=port)

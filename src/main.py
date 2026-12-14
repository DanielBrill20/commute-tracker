import os
from dotenv import find_dotenv, load_dotenv
import requests
import json

API_KEY = 'API_KEY'
URL = 'https://routes.googleapis.com/directions/v2:computeRoutes'
headers = {'Content-Type':'application/json',
           'X-Goog-Api-Key':'',
           'X-Goog-FieldMask':'routes.duration'}

def get_key_from_env() -> str:
    env_path = find_dotenv()
    if not env_path:
        raise FileNotFoundError('.env file not found.')
    load_dotenv(env_path)
    api_key = os.getenv(API_KEY)
    if not api_key:
        raise EnvironmentError(f'Missing required environment variable: {API_KEY}')
    return api_key

def request_route():
    api_key = get_key_from_env()
    headers['X-Goog-Api-Key'] = api_key
    with open('requests.json', 'r') as f:
        data = json.load(f)
    to_work_req = data['toWork']
    to_home_req = data['toHome']
    r = requests.post(url=URL, headers=headers, data=json.dumps(to_work_req))
    print(r.text)
    r = requests.post(url=URL, headers=headers, data=json.dumps(to_home_req))
    print(r.text)

def main():
    request_route()

if __name__ == '__main__':
    main()

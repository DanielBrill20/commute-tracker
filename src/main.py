import json
import os
from datetime import datetime, time
from typing import Any, Dict

import requests
from dotenv import find_dotenv, load_dotenv

REQUIRED_ENVS = ('API_KEY', 'HOME_ADDRESS', 'WORK_ADDRESS')
URL = 'https://routes.googleapis.com/directions/v2:computeRoutes'
TO_WORK_START_HOUR = 6
TO_WORK_END_HOUR = 14
TO_HOME_START_HOUR = 11
TO_HOME_END_HOUR = 19
MINUTES_MARGIN = 10

def load_envs() -> Dict[str, str]:
    env_path = find_dotenv()
    if not env_path:
        raise FileNotFoundError('.env file not found.')
    load_dotenv(env_path)

    envs = {}
    for env in REQUIRED_ENVS:
        envs[env] = os.getenv(env)
        if not envs[env]:
            raise EnvironmentError(
                f'Missing required environment variable: {env}')
    return envs

def build_headers_and_payload() -> Dict[str, Dict[Any, Any]]:
    envs = load_envs()
    headers = {'Content-Type': 'application/json',
               'X-Goog-Api-Key': envs['API_KEY'],
               'X-Goog-FieldMask': 'routes.duration'}
    
    with open('requests_template.json', 'r') as f:
        data = json.load(f)
    to_work_req = data['toWork']
    to_home_req = data['toHome']
    to_work_req['origin']['address'] = envs['HOME_ADDRESS']
    to_work_req['destination']['address'] = envs['WORK_ADDRESS']
    to_home_req['origin']['address'] = envs['WORK_ADDRESS']
    to_home_req['destination']['address'] = envs['HOME_ADDRESS']

    return {'headers': headers, 'to_work': to_work_req, 'to_home': to_home_req}

def request_route() -> None:
    data = build_headers_and_payload()

    current_time = datetime.now().time()
    if (time(hour=TO_WORK_START_HOUR)
            <= current_time
            < time(hour=TO_WORK_END_HOUR, minute=MINUTES_MARGIN)):
        response = requests.post(
            url=URL,
            headers=data['headers'],
            data=json.dumps(data['to_work']))
        print(response.text)
    if (time(hour=TO_HOME_START_HOUR)
                <= current_time
                < time(hour=TO_HOME_END_HOUR, minute=MINUTES_MARGIN)):
        response = requests.post(
            url=URL,
            headers=data['headers'],
            data=json.dumps(data['to_home']))
        print(response.text)

def main():
    request_route()

if __name__ == '__main__':
    main()

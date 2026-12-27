import json
import os
from typing import Any, Dict

import requests
from dotenv import find_dotenv, load_dotenv

REQUIRED_ENVS = ('API_KEY', 'HOME_ADDRESS', 'WORK_ADDRESS')
URL = 'https://routes.googleapis.com/directions/v2:computeRoutes'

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
    response = requests.post(
        url=URL,
        headers=data['headers'],
        data=json.dumps(data['to_work']))
    print(response.text)
    response = requests.post(
        url=URL,
        headers=data['headers'],
        data=json.dumps(data['to_home']))
    print(response.text)

def main():
    request_route()

if __name__ == '__main__':
    main()

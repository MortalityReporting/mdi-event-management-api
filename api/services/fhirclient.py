import requests
from requests.auth import HTTPBasicAuth

from api.utils.settings import get_settings

class FhirClient():
    server_base: str
    basic_auth: HTTPBasicAuth
    content_type_header: any

    def __init__(self):
        settings = get_settings()
        basic_auth_str = settings.raven_fhir_server_basic_auth.split(":")
        self.basic_auth = HTTPBasicAuth(basic_auth_str[0], basic_auth_str[1])
        self.server_base = settings.raven_fhir_server
        self.content_type_header = {'Content-type': 'application/fhir+json'}

    def createResource(self, resource_type, resource):
        response = requests.post(f'{self.server_base}/{resource_type}', resource, auth=self.basic_auth, headers=self.content_type_header).json()
        return response

    def updateResource(self, resource_type, id, resource):
        return {}

    def readResource(self, resource_type, id):
        return {}

    def searchResource(self, resource_type, parameters = None, flatten = False):
        searchset = requests.get(f'{self.server_base}/{resource_type}', auth=self.basic_auth).json()
        if flatten:
            resource_list = []
            for entry in searchset['entry']:
                resource_list.append(entry["resource"])
            return resource_list
        return searchset

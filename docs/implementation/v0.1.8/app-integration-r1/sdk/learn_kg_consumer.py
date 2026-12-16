"""Public Python entrypoint for the scoped Learn-KG consumer SDK."""
import sys
from session import SDK
from loopback_http import build_server, CAPABILITY_HEADER
from consumer_contract import command as validate_request
from response_contract import response as validate_response, offer as verify_offer

def configured(repo,restored,catalog_path,**kwargs):
    # Frozen checkout must remain byte-for-byte unchanged.
    sys.dont_write_bytecode=True
    return SDK.configured(repo,restored,catalog_path,**kwargs)

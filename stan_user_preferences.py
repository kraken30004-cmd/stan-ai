"""Portable preview settings. Network is opt-in. No access to the installed Stan config."""
_NETWORK = False

def set_network(enabled=False):
    global _NETWORK
    _NETWORK = bool(enabled)

def feature_allowed(name):
    if name == "official_network":
        return _NETWORK
    return name == "coding_folder"

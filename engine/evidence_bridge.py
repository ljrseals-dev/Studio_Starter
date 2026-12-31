class GapError(RuntimeError):
    pass

def unavailable(what):
    """No documented apple-cider interface was retrieved, so nothing is guessed or stored."""
    raise GapError(f"GAP: apple-cider interface for {what} not confirmed; nothing was done")

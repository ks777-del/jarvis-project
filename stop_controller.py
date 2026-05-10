import threading


_stop_event = threading.Event()


def request_stop():
    _stop_event.set()


def clear_stop():
    _stop_event.clear()


def is_stop_requested():
    return _stop_event.is_set()

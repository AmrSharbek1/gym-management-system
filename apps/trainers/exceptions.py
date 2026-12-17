class StateConflict(Exception):
    pass


class DuplicateResource(StateConflict):
    pass

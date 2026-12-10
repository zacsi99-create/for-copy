current_taxpayer_id = None


def set_current_taxpayer_id(taxpayer_id):
    global current_taxpayer_id
    current_taxpayer_id = taxpayer_id


def get_current_taxpayer_id():
    return current_taxpayer_id

#// Make Response
def make_response(success=True, message="", data=None, status_code=200, error=None):
    res = {
        "success": success,
        "message": message,
        "status_code": status_code
    }
    if data is not None:
        res["data"] = data
    if not success and error:
        res["error"] = error
    return res

#// Success
def success(message="Success", code=200, data=None):
    return make_response(True, message, data, code)

#// Fail
def fail(message="Error", code=400, error=None, data=None):
    return make_response(False, message, data, code, error)
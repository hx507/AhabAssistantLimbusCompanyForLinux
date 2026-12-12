from module.my_error.my_error import userStopError


def test_user_stop_error_bypasses_broad_exception_handlers() -> None:
    """A broad ``except Exception`` must not swallow a manual stop."""
    broad_caught = False
    try:
        try:
            raise userStopError("用户主动终止程序")
        except Exception:
            broad_caught = True
    except userStopError:
        pass

    assert broad_caught is False

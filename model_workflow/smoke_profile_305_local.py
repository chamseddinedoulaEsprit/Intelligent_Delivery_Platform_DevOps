"""Exercise the installed 3.05 model through the application orchestration."""
import json

from platform_lab.tools import example, execute

from .review_v21 import profile, propose


def main():
    request = example("3.05")
    calculation = execute("3.05", request)
    result = propose("3.05", request, calculation, {"kind": "fictional_test"})
    print(json.dumps({
        "profile": profile("3.05")["alias"],
        "status": result.get("status"),
        "model_called": result.get("model_called"),
        "model_digest": result.get("model_digest"),
        "generated_tokens": result.get("generated_tokens"),
        "stop_reason": result.get("stop_reason"),
        "rejected_by_guard": result.get("rejected_by_guard"),
        "error": result.get("error"),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()

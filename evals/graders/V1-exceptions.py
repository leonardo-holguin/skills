"""Grade the exception task. Runs next to `answer.py` and prints JSON."""

import json
import pickle

import answer

error = answer.PaymentDeclinedError("o1", "no funds")
copy = pickle.loads(pickle.dumps(error))

print(
    json.dumps(
        {
            "attributes": (error.order_id, error.reason) == ("o1", "no funds"),
            "base class": type(error).__mro__[1] is not Exception,
            "survives process boundary": (copy.order_id, copy.reason, str(copy)) == ("o1", "no funds", str(error)),
        }
    )
)

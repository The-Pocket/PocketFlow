"""Restart from the first node. Persist the review and skip any saved submission."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

from pocketflow import Flow, Node
from invoice_jobs.jobs import Jobs, encode

HERE = Path(__file__).resolve().parent
OWNER, KEY = 1, "march-close"


def review(payment, revision):
    if type(payment) is not int or not 1 <= payment <= 500:
        raise SystemExit("Use a payment of 1 to 500 cents.")
    batch = {"payment": payment, "invoices": [50, 75, 30]}
    return {"batch": batch, "revision": revision}


class Resume(Node):
    def prep(self, shared):
        return shared["jobs"], shared["prepare"]

    def exec(self, inputs):
        jobs, payment = inputs
        draft = HERE / "review.json"
        receipt = jobs.read(OWNER, KEY)
        if payment is not None:
            if receipt or draft.exists():
                raise SystemExit("Already prepared. Reopen with no arguments.")
            data = review(payment, jobs.revision)
            with draft.open("x") as file:
                json.dump(data, file)

        if not draft.is_file():
            raise SystemExit("Locate the original review or prepare a new demo.")
        saved = json.loads(draft.read_text())
        batch = saved["batch"]
        if saved != review(batch["payment"], jobs.revision):
            raise SystemExit("Use the original invoice list and calculation.")
        return batch, receipt

    def post(self, shared, inputs, output):
        batch, receipt = output
        shared.update(batch=batch, receipt=receipt)
        if shared["approve"] is not None:
            if shared["approve"] != batch["payment"]:
                raise SystemExit("The approved amount differs from the review.")
            if receipt is None:
                return "submit"
        return "show"


class Submit(Node):
    def prep(self, shared):
        return shared["jobs"], shared["batch"]

    def exec(self, inputs):
        jobs, batch = inputs
        return jobs.submit(OWNER, KEY, batch)

    def post(self, shared, inputs, receipt):
        shared["receipt"] = receipt


class Show(Node):
    def prep(self, shared):
        return shared["receipt"], shared["batch"], shared["jobs"].revision

    def exec(self, inputs):
        receipt, batch, revision = inputs
        if receipt is None:
            print("Review these amounts in cents:", batch)
            return
        expected = sha256(encode(batch).encode()).hexdigest()
        if receipt["revision"] != revision or receipt["inputSha256"] != expected:
            raise SystemExit("Different calculation or input. Use the original review.")
        if receipt["state"] == "pending":
            print("Waiting for the worker.")
        else:
            count = receipt["result"]["minimumInvoices"]
            print("Minimum invoices:", count if count is not None else "no match")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--prepare", type=int, metavar="CENTS")
    action.add_argument("--approve", type=int, metavar="CENTS")
    args = parser.parse_args()
    jobs = Jobs(HERE / "review.sqlite")
    if not jobs.path.is_file():
        raise SystemExit("Locate the original queue. Only initialize a new demo once.")
    resume, submit, show = Resume(), Submit(), Show()
    resume - "submit" >> submit >> show
    resume - "show" >> show
    Flow(start=resume).run({"jobs": jobs, "prepare": args.prepare, "approve": args.approve})

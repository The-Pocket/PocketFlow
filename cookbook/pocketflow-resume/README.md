# Resume a flow after human approval

You have a payment of 125 cents and three invoices for 50, 75 and 30 cents.
Someone needs to approve the calculation before a worker finds the fewest
invoices that add up to 125. Can you stop the process today, approve
tomorrow and still get the answer if you lose the reply?

Each run starts at `Resume` with a fresh `shared` dictionary. It looks for
the review and the job in the same folder.

- `review.json` saves the payment, invoices and calculation revision once.
  A later run can display the same review before anyone approves it.
- One SQLite row records the approved job and, later, its result. If that
  receipt exists, `Resume` routes straight to `Show` and skips `Submit`.

## Try it

Use Python 3.11+ with pip, SQLite and a POSIX shell in this directory.
The commands copy PocketFlow from this checkout and generate a local
SQLite worker from a hash-checked Primitive Systems wheel. The worker
uses the Python standard library. You can read
[the worker code](https://github.com/primitivesystemsdev/examples/tree/7a792edfdb6cb46215153c2c6254fbc4ffa602a6/python/first_worker/app_jobs)
before running it. After setup the example runs offline without a model
or server. All amounts are synthetic. No money moves.

```sh
demo=$(mktemp -d "$HOME/invoice-review.XXXXXX") &&
  cp -R main.py ../../pocketflow "$demo/" && cd "$demo" &&
  wheel=primitive_fastapi_forecast_demo-0.0.4-py3-none-any.whl &&
  python3 -m pip download --no-index --no-deps \
    "https://github.com/primitivesystemsdev/examples/releases/download/python-worker-7a792edf/$wheel#sha256=e206f96f260eebabd980bd18f210cf0a29a7c01328be5a2234241b1a58fc210f" &&
  PYTHONPATH="./$wheel" python3 -BPS -c 'from first_worker.scaffold import main; main()' invoice_jobs --app-jobs &&
  pwd
```

Save the printed folder path. Inspect `invoice_jobs/jobs.py` and
`invoice_jobs/calculation.py` before running. Create the queue **once**.

```sh
python3 -m invoice_jobs init "$PWD/review.sqlite"
python3 main.py --prepare 125
```

You can exit now. From the same folder later, `python3 main.py` reopens the
review. If you approve matching 125 cents against the synthetic invoices
of 50, 75 and 30 cents, run this once. The redirect simulates a lost reply.

```sh
python3 main.py --approve 125 >/dev/null
```

In a fresh terminal, return to the **same folder** to finish the job.

```sh
python3 main.py                              # Waiting for the worker.
python3 -m invoice_jobs work "$PWD/review.sqlite"
python3 main.py                              # Minimum invoices: 2
```

The two invoices are 50 and 75 cents. Try the last command again.
It reads the saved answer. Keep the folder and queue together. A new queue
would lose the record of your approval.

Use a private folder, one user and one worker for this example. A crash
can repeat the pure calculation. To adapt the pattern, use a stable request
ID per approved input and verify the input and calculation revision on
resume. This example saves one decision and its result. For a chat,
you would also need to save the messages you want to recover.

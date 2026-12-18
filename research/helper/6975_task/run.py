# Evidence snapshot: read-only get-run 50338218005 at 2026-12-19 00:47 CST
run_id=50338218005; name="fetch-daily"; status="queued"; conclusion=None
created_at="2026-12-18T16:27:52Z"
completed = (status=="completed" and conclusion=="success")
print(f"run={run_id} name={name} status={status} conclusion={conclusion} created_at={created_at}")
print(f"completed_success={completed} close_6712_6725={completed} daily_bs=unverified")
print("action=wait_no_manual_trigger formal_pass=0")

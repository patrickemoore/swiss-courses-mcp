"""Detach billing from the project once the budget's actual cost reaches its amount."""

import base64
import json
import os

import functions_framework
from cloudevents.http import CloudEvent
from google.cloud import billing_v1


@functions_framework.cloud_event
def stop_billing(event: CloudEvent) -> None:
    """Handle one budget notification from Pub/Sub."""
    note = json.loads(base64.b64decode(event.data["message"]["data"]))
    cost, budget = float(note["costAmount"]), float(note["budgetAmount"])
    if cost < budget:
        print(f"cost {cost} below budget {budget}; nothing to do")  # noqa: T201
        return
    name = f"projects/{os.environ['PROJECT_ID']}"
    client = billing_v1.CloudBillingClient()
    if not client.get_project_billing_info(name=name).billing_enabled:
        return
    client.update_project_billing_info(
        name=name, project_billing_info=billing_v1.ProjectBillingInfo(billing_account_name="")
    )
    print(f"cost {cost} reached budget {budget}: billing detached from {name}")  # noqa: T201

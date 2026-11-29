"""A deterministic, loopback-only A2A trip agent for the course labs."""

import argparse
import re

import uvicorn
from starlette.applications import Starlette

from a2a.helpers import (
    get_message_text,
    new_task_from_user_message,
    new_text_message,
    new_text_part,
)
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore, TaskUpdater
from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill, TaskState


class TripPlanner(AgentExecutor):
    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        task = context.current_task
        is_resume = task is not None
        if task is None:
            task = new_task_from_user_message(context.message)
            await event_queue.enqueue_event(task)

        updater = TaskUpdater(event_queue, task.id, task.context_id)
        text = (get_message_text(context.message) or "").strip()
        match = re.search(r"\bto\s+(.+)", text, flags=re.IGNORECASE)
        destination = (match.group(1) if match else text if is_resume else "").strip(" .?!")
        await updater.update_status(
            TaskState.TASK_STATE_WORKING, message=new_text_message("Planning your trip.")
        )
        if not destination:
            await updater.requires_input(message=new_text_message("Where do you want to go?"))
            return

        for step in (f"Destination: {destination}", "Book a flight", "Choose a hotel"):
            await updater.add_artifact([new_text_part(step)], name="trip-plan")
        await updater.complete(message=new_text_message("Trip plan ready."))

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        task = context.current_task
        if task is None:
            raise RuntimeError("Cannot cancel without a current task")
        updater = TaskUpdater(event_queue, task.id, task.context_id)
        await updater.cancel(message=new_text_message("Trip planning cancelled."))


def create_app(port: int) -> Starlette:
    card = AgentCard(
        name="Shikumi Trip Planner",
        description="A deterministic teaching agent; no travel is actually booked.",
        version="1.0.0",
        capabilities=AgentCapabilities(streaming=True),
        supported_interfaces=[
            AgentInterface(
                protocol_binding="JSONRPC",
                url=f"http://127.0.0.1:{port}/",
                protocol_version="1.0",
            )
        ],
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain"],
        skills=[
            AgentSkill(
                id="plan_trip",
                name="Plan a trip",
                description="Create a short, deterministic trip plan.",
                tags=["travel"],
                examples=["Plan a trip to Kyoto"],
            )
        ],
    )
    handler = DefaultRequestHandler(
        agent_executor=TripPlanner(), task_store=InMemoryTaskStore(), agent_card=card
    )
    return Starlette(
        routes=create_agent_card_routes(card) + create_jsonrpc_routes(handler, rpc_url="/")
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8315)
    args = parser.parse_args()
    uvicorn.run(create_app(args.port), host="127.0.0.1", port=args.port, log_level="warning")

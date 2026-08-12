"""
FastAPI main application.
"""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database.database import get_db, init_db
from ..models.conversation import Conversation
from ..models.ticket import Ticket, TicketCreate, TicketUpdate
from ..services.conversation_service import ConversationService
from ..services.support_service import SupportService
from ..services.ticket_service import TicketService

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create database tables before the app starts serving."""
    init_db()
    yield


app = FastAPI(
    title="Customer Support Agent API",
    description="Multi-agent customer support system using CrewAI",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS. Set ALLOWED_ORIGINS to a comma-separated list in production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ALLOWED_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Lazy initialization of support service
_support_service = None


def get_support_service():
    """Get or create support service instance."""
    global _support_service
    if _support_service is None:
        _support_service = SupportService()
    return _support_service


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint."""
    return {"message": "Customer Support Agent API", "version": "1.0.0"}


# Health check
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


# Ticket endpoints
@app.post("/api/tickets", response_model=Ticket)
async def create_ticket(ticket: TicketCreate, db: Session = Depends(get_db)):
    """Create a new support ticket."""
    return TicketService.create_ticket(db, ticket)


@app.get("/api/tickets", response_model=list[Ticket])
async def get_tickets(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Get all tickets."""
    return TicketService.get_all_tickets(db, skip=skip, limit=limit)


@app.get("/api/tickets/{ticket_id}", response_model=Ticket)
async def get_ticket(ticket_id: int, db: Session = Depends(get_db)):
    """Get a specific ticket."""
    ticket = TicketService.get_ticket(db, ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


@app.get("/api/tickets/customer/{customer_id}", response_model=list[Ticket])
async def get_customer_tickets(customer_id: str, db: Session = Depends(get_db)):
    """Get all tickets for a customer."""
    return TicketService.get_tickets_by_customer(db, customer_id)


@app.patch("/api/tickets/{ticket_id}", response_model=Ticket)
async def update_ticket(
    ticket_id: int, ticket_update: TicketUpdate, db: Session = Depends(get_db)
):
    """Update a ticket."""
    ticket = TicketService.update_ticket(db, ticket_id, ticket_update)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


@app.delete("/api/tickets/{ticket_id}")
async def delete_ticket(ticket_id: int, db: Session = Depends(get_db)):
    """Delete a ticket."""
    success = TicketService.delete_ticket(db, ticket_id)
    if not success:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return {"message": "Ticket deleted successfully"}


# Conversation endpoints
@app.post("/api/conversations", response_model=Conversation)
async def create_conversation(
    customer_id: str, ticket_id: int | None = None, db: Session = Depends(get_db)
):
    """Create a new conversation."""
    return ConversationService.create_conversation(db, customer_id, ticket_id)


@app.get("/api/conversations/{conversation_id}", response_model=Conversation)
async def get_conversation(conversation_id: int, db: Session = Depends(get_db)):
    """Get a conversation with all messages."""
    conversation = ConversationService.get_conversation(db, conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


@app.get("/api/conversations/ticket/{ticket_id}", response_model=Conversation)
async def get_conversation_by_ticket(ticket_id: int, db: Session = Depends(get_db)):
    """Get conversation for a ticket."""
    conversation = ConversationService.get_conversation_by_ticket(db, ticket_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


# Support endpoints
class MessageRequest(BaseModel):
    customer_id: str
    message: str
    conversation_id: int | None = None
    ticket_id: int | None = None
    priority: str = "medium"


@app.post("/api/support/message")
async def handle_message(request: MessageRequest, db: Session = Depends(get_db)):
    """Handle a customer message and get agent response."""
    try:
        support_service = get_support_service()
        result = support_service.handle_customer_message(
            db=db,
            customer_id=request.customer_id,
            message=request.message,
            conversation_id=request.conversation_id,
            ticket_id=request.ticket_id,
            priority=request.priority,
        )
        return result
    except Exception as e:
        logger.exception(
            "Failed to handle message for customer %s", request.customer_id
        )
        raise HTTPException(
            status_code=500, detail="Failed to generate a support response"
        ) from e


@app.post("/api/support/ticket")
async def create_ticket_and_start_conversation(
    customer_id: str,
    subject: str,
    description: str,
    priority: str = "medium",
    db: Session = Depends(get_db),
):
    """Create a ticket and start a conversation."""
    # Create ticket
    ticket = TicketService.create_ticket(
        db,
        TicketCreate(
            customer_id=customer_id,
            subject=subject,
            description=description,
            priority=priority,
        ),
    )

    # Handle initial message
    support_service = get_support_service()
    result = support_service.handle_customer_message(
        db=db,
        customer_id=customer_id,
        message=description,
        ticket_id=ticket.id,
        priority=priority,
    )

    return {"ticket": ticket, "conversation": result}


CHAT_TEMPLATE = os.path.join(
    os.path.dirname(__file__), "..", "..", "frontend", "templates", "chat.html"
)


@app.get("/chat", response_class=HTMLResponse)
async def chat_page():
    """Serve the chat interface."""
    if not os.path.exists(CHAT_TEMPLATE):
        raise HTTPException(status_code=404, detail="Chat interface not found")
    with open(CHAT_TEMPLATE, encoding="utf-8") as f:
        return f.read()

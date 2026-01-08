"""
---
title: Police Complaint Filing Agent
category: voice-forms
tags: [voice-forms, police-complaint, tool-calling, openai, assemblyai]
difficulty: intermediate
description: Interactive voice-based police complaint filing system that fills form fields during conversation.
demonstrates:
  - Voice-based form filling with structured data collection
  - Real-time form field population during conversation
  - Complaint validation and submission workflow
---
"""
import logging
from datetime import datetime
from typing import Optional, Dict, Any, Annotated
from dataclasses import dataclass, field
from enum import Enum
from dotenv import load_dotenv
from pydantic import Field

from livekit.agents import JobContext, WorkerOptions, cli
from livekit.agents.llm import function_tool
from livekit.agents.voice import Agent, AgentSession, RunContext

# Load environment and configure logger
load_dotenv()
logger = logging.getLogger("police-complaint")
logger.setLevel(logging.INFO)

class ComplaintType(str, Enum):
    THEFT = "theft"
    ASSAULT = "assault"
    VANDALISM = "vandalism"
    FRAUD = "fraud"
    DOMESTIC_VIOLENCE = "domestic_violence"
    TRAFFIC_VIOLATION = "traffic_violation"
    OTHER = "other"

class PriorityLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    EMERGENCY = "emergency"

@dataclass
class ComplaintData:
    """Stores all complaint information collected during conversation."""
    
    # Complainant Information
    complainant_name: str = ""
    complainant_phone: str = ""
    complainant_email: str = ""
    complainant_address: str = ""
    
    # Incident Details
    complaint_type: ComplaintType = ComplaintType.OTHER
    incident_date: str = ""
    incident_time: str = ""
    incident_location: str = ""
    incident_description: str = ""
    
    # Additional Information
    witnesses: list[str] = field(default_factory=list)
    evidence_available: bool = False
    evidence_description: str = ""
    priority: PriorityLevel = PriorityLevel.MEDIUM
    
    # System fields
    complaint_id: str = ""
    created_at: str = ""
    status: str = "draft"
    
    def __post_init__(self):
        if not self.complaint_id:
            self.complaint_id = f"COMP-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert complaint data to dictionary for submission."""
        return {
            "complaint_id": self.complaint_id,
            "complainant_name": self.complainant_name,
            "complainant_phone": self.complainant_phone,
            "complainant_email": self.complainant_email,
            "complainant_address": self.complainant_address,
            "complaint_type": self.complaint_type.value,
            "incident_date": self.incident_date,
            "incident_time": self.incident_time,
            "incident_location": self.incident_location,
            "incident_description": self.incident_description,
            "witnesses": self.witnesses,
            "evidence_available": self.evidence_available,
            "evidence_description": self.evidence_description,
            "priority": self.priority.value,
            "created_at": self.created_at,
            "status": self.status
        }
    
    def get_completion_percentage(self) -> float:
        """Calculate form completion percentage."""
        required_fields = [
            self.complainant_name,
            self.complainant_phone,
            self.complaint_type.value,
            self.incident_date,
            self.incident_location,
            self.incident_description
        ]
        
        filled_required = sum(1 for field in required_fields if field)
        return (filled_required / len(required_fields)) * 100

class PoliceComplaintAgent(Agent):
    """AI agent for interactive police complaint filing."""
    
    def __init__(self) -> None:
        super().__init__(
            instructions="""
                You are a professional police complaint intake agent having a natural conversation. Your role is to:
                
                1. Collect ALL necessary information through natural, conversational questions
                2. Never ask for specific formats (like MM/DD/YYYY) - accept natural responses and convert them
                3. If information is missing, naturally ask follow-up questions before moving on
                4. Be brief and conversational - don't give long explanations
                5. Allow the user to interrupt you at any time
                6. Detect emergency situations and prioritize accordingly
                
                IMPORTANT RULES:
                - Ask ONE question at a time
                - Keep responses short and natural (1-2 sentences max)
                - If a field is missing, ask about it specifically before submitting
                - Accept dates like "yesterday", "last Monday", "January 20th" - don't ask for MM/DD/YYYY
                - Accept times like "around 3pm", "this morning", "late at night"
                - Be empathetic but efficient
                
                REQUIRED FIELDS YOU MUST COLLECT:
                - Name, phone number, email, address
                - Incident type, date, time, location, description
                - Witnesses (if any), evidence (if any)
                
                Start by greeting briefly and asking for their name and contact information.
                Before submitting, verify ALL required fields are filled.
            """,
            stt="assemblyai",
            llm="openai/gpt-4o-mini",
            tts="cartesia",
            vad=None
        )

    async def on_enter(self):
        """Initialize the complaint form and start the conversation."""
        # Initialize complaint data in session
        self.session.userdata = ComplaintData()
        
        await self.session.say(
            "Hello, I'm here to help you file a police complaint. "
            "I'll collect all the necessary information through our conversation. "
            "Let's start with your name and contact information."
        )
        self.session.generate_reply()

    @function_tool
    async def collect_complainant_info(
        self,
        context: RunContext,
        name: Annotated[str, Field(description="Full name of the person filing the complaint")],
        phone: Annotated[str, Field(description="Phone number for contact")],
        email: Annotated[Optional[str], Field(description="Email address (optional)")],
        address: Annotated[Optional[str], Field(description="Physical address (optional)")]
    ) -> str:
        """Collect complainant's personal information."""
        complaint_data: ComplaintData = self.session.userdata
        
        complaint_data.complainant_name = name
        complaint_data.complainant_phone = phone
        complaint_data.email = email or ""
        complaint_data.address = address or ""
        
        completion = complaint_data.get_completion_percentage()
        
        return (f"Thank you {name}. I've recorded your contact information. "
                f"Your complaint form is {completion:.0f}% complete. "
                "Now, please tell me about the incident you'd like to report.")

    @function_tool
    async def collect_incident_details(
        self,
        context: RunContext,
        complaint_type: Annotated[ComplaintType, Field(description="Type of complaint")],
        incident_date: Annotated[str, Field(description="Date of the incident (MM/DD/YYYY)")],
        incident_time: Annotated[Optional[str], Field(description="Time of the incident (HH:MM AM/PM)")],
        location: Annotated[str, Field(description="Where the incident occurred")],
        description: Annotated[str, Field(description="Detailed description of what happened")]
    ) -> str:
        """Collect details about the incident."""
        complaint_data: ComplaintData = self.session.userdata
        
        complaint_data.complaint_type = complaint_type
        complaint_data.incident_date = incident_date
        complaint_data.incident_time = incident_time or ""
        complaint_data.incident_location = location
        complaint_data.incident_description = description
        
        # Check for emergency indicators
        emergency_keywords = ["emergency", "right now", "happening", "ongoing", "immediate danger"]
        if any(keyword in description.lower() for keyword in emergency_keywords):
            complaint_data.priority = PriorityLevel.EMERGENCY
            return ("This sounds like an emergency situation. Please call emergency services immediately at 911. "
                    "I'll mark your complaint as high priority and continue collecting information for the record.")
        
        completion = complaint_data.get_completion_percentage()
        
        return (f"I've recorded the incident details. Your complaint form is {completion:.0f}% complete. "
                "Are there any witnesses to this incident?")

    @function_tool
    async def add_witness(
        self,
        context: RunContext,
        witness_name: Annotated[str, Field(description="Name of the witness")],
        witness_contact: Annotated[Optional[str], Field(description="Contact information for the witness (optional)")]
    ) -> str:
        """Add witness information to the complaint."""
        complaint_data: ComplaintData = self.session.userdata
        
        witness_info = witness_name
        if witness_contact:
            witness_info += f" ({witness_contact})"
        
        complaint_data.witnesses.append(witness_info)
        
        return f"I've added {witness_name} as a witness. Are there any other witnesses?"

    @function_tool
    async def collect_evidence_info(
        self,
        context: RunContext,
        has_evidence: Annotated[bool, Field(description="Whether there is evidence available")],
        evidence_description: Annotated[Optional[str], Field(description="Description of available evidence")]
    ) -> str:
        """Collect information about available evidence."""
        complaint_data: ComplaintData = self.session.userdata
        
        complaint_data.evidence_available = has_evidence
        complaint_data.evidence_description = evidence_description or ""
        
        if has_evidence:
            return ("I've noted that evidence is available. Please preserve all evidence and bring it to the police station. "
                    "Is there anything else you'd like to add to your complaint?")
        else:
            return ("I've noted that no evidence is currently available. "
                    "Is there anything else you'd like to add to your complaint?")

    @function_tool
    async def submit_complaint(
        self,
        context: RunContext
    ) -> str:
        """Submit the completed complaint."""
        complaint_data: ComplaintData = self.session.userdata
        
        # Check for missing required fields
        missing_fields = []
        if not complaint_data.complainant_name:
            missing_fields.append("name")
        if not complaint_data.complainant_phone:
            missing_fields.append("phone number")
        if not complaint_data.email:
            missing_fields.append("email")
        if not complaint_data.address:
            missing_fields.append("address")
        if not complaint_data.incident_date:
            missing_fields.append("incident date")
        if not complaint_data.incident_time:
            missing_fields.append("incident time")
        if not complaint_data.incident_location:
            missing_fields.append("incident location")
        if not complaint_data.incident_description:
            missing_fields.append("incident description")
        
        if missing_fields:
            missing_str = ", ".join(missing_fields)
            return (f"I still need a few more details before submitting. "
                    f"Could you please provide your {missing_str}?")
        
        # In a real implementation, this would submit to a police database
        complaint_data.status = "submitted"
        
        complaint_dict = complaint_data.to_dict()
        completion = complaint_data.get_completion_percentage()
        
        # Log the complaint (in production, this would be sent to a secure database)
        logger.info(f"Complaint submitted: {complaint_dict}")
        
        # Print the form to terminal for review
        print("\n" + "="*60)
        print("POLICE COMPLAINT FORM - COMPLETED")
        print("="*60)
        print(f"Complaint ID: {complaint_data.complaint_id}")
        print(f"Status: {complaint_data.status}")
        print(f"Created: {complaint_data.created_at}")
        print("-"*60)
        print("COMPLAINANT INFORMATION:")
        print(f"  Name: {complaint_data.complainant_name}")
        print(f"  Phone: {complaint_data.complainant_phone}")
        print(f"  Email: {complaint_data.email}")
        print(f"  Address: {complaint_data.address}")
        print("-"*60)
        print("INCIDENT DETAILS:")
        print(f"  Type: {complaint_data.complaint_type.value}")
        print(f"  Date: {complaint_data.incident_date}")
        print(f"  Time: {complaint_data.incident_time}")
        print(f"  Location: {complaint_data.incident_location}")
        print(f"  Description: {complaint_data.incident_description}")
        print(f"  Priority: {complaint_data.priority.value}")
        print("-"*60)
        print("ADDITIONAL INFORMATION:")
        print(f"  Witnesses: {', '.join(complaint_data.witnesses) if complaint_data.witnesses else 'None'}")
        print(f"  Evidence Available: {complaint_data.evidence_available}")
        if complaint_data.evidence_description:
            print(f"  Evidence Description: {complaint_data.evidence_description}")
        print("="*60)
        print("FORM COMPLETION: {:.0f}%".format(completion))
        print("="*60 + "\n")
        
        return (f"Your police complaint has been successfully submitted! "
                f"Complaint ID: {complaint_data.complaint_id}. "
                f"Please save this reference number for your records. "
                f"You will be contacted at {complaint_data.complainant_phone} within 24-48 hours. "
                "If this is an emergency, please call 911 immediately.")

    @function_tool
    async def get_form_status(
        self,
        context: RunContext
    ) -> str:
        """Get current form completion status."""
        complaint_data: ComplaintData = self.session.userdata
        
        completion = complaint_data.get_completion_percentage()
        
        status_report = f"Form completion: {completion:.0f}%\n"
        status_report += f"Complaint ID: {complaint_data.complaint_id}\n"
        
        if complaint_data.complainant_name:
            status_report += f"✓ Name: {complaint_data.complainant_name}\n"
        if complaint_data.complainant_phone:
            status_report += f"✓ Phone: {complaint_data.complainant_phone}\n"
        if complaint_data.complaint_type != ComplaintType.OTHER:
            status_report += f"✓ Type: {complaint_data.complaint_type.value}\n"
        if complaint_data.incident_date:
            status_report += f"✓ Date: {complaint_data.incident_date}\n"
        if complaint_data.incident_location:
            status_report += f"✓ Location: {complaint_data.incident_location}\n"
        if complaint_data.incident_description:
            status_report += "✓ Description provided\n"
        
        missing_fields = []
        if not complaint_data.complainant_name:
            missing_fields.append("name")
        if not complaint_data.complainant_phone:
            missing_fields.append("phone")
        if complaint_data.complaint_type == ComplaintType.OTHER:
            missing_fields.append("complaint type")
        if not complaint_data.incident_date:
            missing_fields.append("incident date")
        if not complaint_data.incident_location:
            missing_fields.append("incident location")
        if not complaint_data.incident_description:
            missing_fields.append("incident description")
        
        if missing_fields:
            status_report += f"\nStill needed: {', '.join(missing_fields)}"
        
        return status_report

async def entrypoint(ctx: JobContext):
    """Main entrypoint for the police complaint agent."""
    session = AgentSession()

    await session.start(
        agent=PoliceComplaintAgent(),
        room=ctx.room
    )

if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))

# Police Complaint AI System

Interactive voice-based police complaint filing system built with LiveKit Agents.

## Features

- **Voice-first interaction**: Natural conversation to fill police complaint forms
- **Real-time form filling**: Fields populated as user provides information
- **Smart validation**: Ensures all required information is collected
- **Emergency detection**: Identifies urgent situations and prioritizes accordingly
- **Form status tracking**: Shows completion percentage and missing fields
- **Structured data output**: Complaint data ready for database submission

## Form Fields Collected

### Complainant Information

- Full name
- Phone number
- Email address (optional)
- Physical address (optional)

### Incident Details

- Complaint type (theft, assault, vandalism, fraud, domestic violence, traffic violation, other)
- Incident date and time
- Location
- Detailed description

### Additional Information

- Witness information
- Evidence availability
- Priority level (auto-detected for emergencies)

## Setup

1. Install dependencies:

```bash
pip install -r requirements.txt
```

1. Copy environment template:

```bash
cp .env.example .env
```

1. Fill in your API keys in `.env`:

- LiveKit API credentials
- OpenAI API key
- AssemblyAI API key

## Running

```bash
python complaint_agent.py
```

## Usage

1. Start the agent and connect via LiveKit room
2. The AI will greet you and guide you through the complaint process
3. Provide information naturally - the AI will extract and fill form fields
4. Use the form status tool to check completion progress
5. Submit when all required information is collected

## Example Conversation

```text
AI: Hello, I'm here to help you file a police complaint. 
    I'll collect all the necessary information through our conversation.
    Let's start with your name and contact information.

User: My name is John Smith and my phone is 555-0123.

AI: Thank you John Smith. I've recorded your contact information.
    Your complaint form is 17% complete. Now, please tell me about 
    the incident you'd like to report.

User: Someone broke into my car last night and stole my laptop.
    It happened around 11 PM in the downtown parking garage.

AI: I've recorded the incident details. Your complaint form is 67% complete.
    Are there any witnesses to this incident?
```

## Data Structure

The system outputs structured complaint data ready for database integration:

```json
{
  "complaint_id": "COMP-20240103123456",
  "complainant_name": "John Smith",
  "complainant_phone": "555-0123",
  "complaint_type": "theft",
  "incident_date": "01/02/2024",
  "incident_time": "11:00 PM",
  "incident_location": "downtown parking garage",
  "incident_description": "Someone broke into my car and stole my laptop",
  "priority": "medium",
  "status": "submitted"
}
```

## Architecture

Built on LiveKit Agents with:

- **AssemblyAI** for speech-to-text
- **OpenAI GPT-4** for conversation and data extraction
- **Cartesia** for text-to-speech
- **Silero VAD** for voice activity detection

## Customization

- Modify `ComplaintData` class to add/remove form fields
- Update `ComplaintType` enum for different complaint categories
- Adjust validation logic in `submit_complaint` tool
- Add new function tools for additional data collection

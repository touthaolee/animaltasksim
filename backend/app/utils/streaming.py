"""Streaming utilities for real-time updates."""
import json
from typing import AsyncGenerator, Dict, Any
import asyncio


class EventStream:
    """Server-Sent Events stream for real-time updates."""
    
    def __init__(self):
        self.clients = set()
    
    def add_client(self, client):
        """Add a client to the stream."""
        self.clients.add(client)
    
    def remove_client(self, client):
        """Remove a client from the stream."""
        self.clients.discard(client)
    
    async def send_event(self, event: str, data: Dict[str, Any]):
        """
        Send an event to all connected clients.
        
        Args:
            event: Event name
            data: Event data
        """
        message = f"event: {event}\ndata: {json.dumps(data)}\n\n"
        
        dead_clients = set()
        for client in self.clients:
            try:
                await client.put(message)
            except:
                dead_clients.add(client)
        
        # Clean up dead clients
        for client in dead_clients:
            self.remove_client(client)


async def format_sse(event: str, data: Dict[str, Any]) -> str:
    """
    Format data as Server-Sent Event.
    
    Args:
        event: Event name
        data: Event data
        
    Returns:
        Formatted SSE message
    """
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


async def stream_trials(log_file: str) -> AsyncGenerator[str, None]:
    """
    Stream trial data from NDJSON log file.
    
    Args:
        log_file: Path to NDJSON log file
        
    Yields:
        JSON trial data
    """
    try:
        with open(log_file, 'r') as f:
            for line in f:
                if line.strip():
                    yield await format_sse("trial", json.loads(line))
                    await asyncio.sleep(0.01)  # Small delay to prevent overwhelming clients
    except FileNotFoundError:
        yield await format_sse("error", {"message": "Log file not found"})

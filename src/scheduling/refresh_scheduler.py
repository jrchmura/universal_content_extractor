"""Refresh Scheduler for managing extraction cadence."""

import json
import os
from typing import Dict, Optional
from datetime import datetime, timedelta
from enum import Enum


class RefreshCadence(Enum):
    """Refresh cadence options."""
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


class RefreshScheduler:
    """
    Manages refresh cadence scheduling for content extraction.
    
    Supports: hourly, daily, weekly, monthly (default: daily)
    Maintains independent schedules per source.
    """
    
    DEFAULT_CADENCE = RefreshCadence.DAILY
    
    # Cadence intervals in seconds
    CADENCE_INTERVALS = {
        RefreshCadence.HOURLY: 3600,      # 1 hour
        RefreshCadence.DAILY: 86400,      # 24 hours
        RefreshCadence.WEEKLY: 604800,    # 7 days
        RefreshCadence.MONTHLY: 2592000,  # 30 days
    }
    
    def __init__(self, schedule_storage_path: str = '.schedules'):
        """
        Initialize refresh scheduler.
        
        Args:
            schedule_storage_path: Directory to store schedule state
        """
        self.schedule_storage_path = schedule_storage_path
        os.makedirs(schedule_storage_path, exist_ok=True)
    
    def should_trigger_extraction(
        self,
        source_id: str,
        refresh_cadence: RefreshCadence = DEFAULT_CADENCE,
        current_time: Optional[datetime] = None
    ) -> bool:
        """
        Check if refresh_cadence time has elapsed for a source.
        
        Args:
            source_id: Source identifier
            refresh_cadence: Refresh cadence (hourly, daily, weekly, monthly)
            current_time: Current time (default: datetime.now())
            
        Returns:
            True if extraction should be triggered
        """
        if current_time is None:
            current_time = datetime.now()
        
        # Get last extraction timestamp
        last_extraction = self._load_last_extraction(source_id)
        
        if last_extraction is None:
            # Never extracted before, trigger extraction
            return True
        
        # Calculate time elapsed since last extraction
        time_elapsed = (current_time - last_extraction).total_seconds()
        
        # Get cadence interval
        cadence_interval = self.CADENCE_INTERVALS[refresh_cadence]
        
        # Trigger if elapsed time >= cadence interval
        return time_elapsed >= cadence_interval
    
    def record_extraction(
        self,
        source_id: str,
        extraction_timestamp: Optional[datetime] = None
    ) -> None:
        """
        Record extraction timestamp for a source.
        
        Args:
            source_id: Source identifier
            extraction_timestamp: Extraction timestamp (default: datetime.now())
        """
        if extraction_timestamp is None:
            extraction_timestamp = datetime.now()
        
        # Store extraction timestamp
        schedule_data = {
            'source_id': source_id,
            'last_extraction_timestamp': extraction_timestamp.isoformat()
        }
        
        schedule_path = self._get_schedule_path(source_id)
        with open(schedule_path, 'w') as f:
            json.dump(schedule_data, f, indent=2)
    
    def get_next_extraction_time(
        self,
        source_id: str,
        refresh_cadence: RefreshCadence = DEFAULT_CADENCE
    ) -> Optional[datetime]:
        """
        Calculate next scheduled extraction time for a source.
        
        Args:
            source_id: Source identifier
            refresh_cadence: Refresh cadence (hourly, daily, weekly, monthly)
            
        Returns:
            Next extraction datetime or None if never extracted
        """
        last_extraction = self._load_last_extraction(source_id)
        
        if last_extraction is None:
            return None
        
        # Get cadence interval
        cadence_interval = self.CADENCE_INTERVALS[refresh_cadence]
        
        # Calculate next extraction time
        next_extraction = last_extraction + timedelta(seconds=cadence_interval)
        
        return next_extraction
    
    def get_time_until_next_extraction(
        self,
        source_id: str,
        refresh_cadence: RefreshCadence = DEFAULT_CADENCE,
        current_time: Optional[datetime] = None
    ) -> Optional[float]:
        """
        Get seconds until next extraction for a source.
        
        Args:
            source_id: Source identifier
            refresh_cadence: Refresh cadence
            current_time: Current time (default: datetime.now())
            
        Returns:
            Seconds until next extraction or None if never extracted
        """
        if current_time is None:
            current_time = datetime.now()
        
        next_extraction = self.get_next_extraction_time(source_id, refresh_cadence)
        
        if next_extraction is None:
            return None
        
        time_until = (next_extraction - current_time).total_seconds()
        
        # Return 0 if time has already passed
        return max(0, time_until)
    
    def validate_cadence(self, cadence_str: str) -> RefreshCadence:
        """
        Validate and convert cadence string to RefreshCadence enum.
        
        Args:
            cadence_str: Cadence string (hourly, daily, weekly, monthly)
            
        Returns:
            RefreshCadence enum
            
        Raises:
            ValueError: If cadence string is invalid
        """
        try:
            return RefreshCadence(cadence_str.lower())
        except ValueError:
            valid_values = [c.value for c in RefreshCadence]
            raise ValueError(
                f"Invalid refresh_cadence: {cadence_str}. "
                f"Valid values: {', '.join(valid_values)}"
            )
    
    def get_all_scheduled_sources(self) -> Dict[str, datetime]:
        """
        Get all sources with their last extraction timestamps.
        
        Returns:
            Dict mapping source_id to last extraction timestamp
        """
        sources = {}
        
        if not os.path.exists(self.schedule_storage_path):
            return sources
        
        for filename in os.listdir(self.schedule_storage_path):
            if filename.endswith('.json'):
                source_id = filename.replace('.json', '')
                last_extraction = self._load_last_extraction(source_id)
                if last_extraction:
                    sources[source_id] = last_extraction
        
        return sources
    
    def delete_schedule(self, source_id: str) -> None:
        """
        Delete schedule for a source.
        
        Args:
            source_id: Source identifier
        """
        schedule_path = self._get_schedule_path(source_id)
        if os.path.exists(schedule_path):
            os.remove(schedule_path)
    
    def _load_last_extraction(self, source_id: str) -> Optional[datetime]:
        """Load last extraction timestamp for a source."""
        schedule_path = self._get_schedule_path(source_id)
        
        if not os.path.exists(schedule_path):
            return None
        
        try:
            with open(schedule_path, 'r') as f:
                data = json.load(f)
            
            timestamp_str = data.get('last_extraction_timestamp')
            if timestamp_str:
                return datetime.fromisoformat(timestamp_str)
        
        except (json.JSONDecodeError, KeyError, ValueError):
            return None
        
        return None
    
    def _get_schedule_path(self, source_id: str) -> str:
        """Get full path to schedule file for a source."""
        # Sanitize source_id for filename
        safe_source_id = source_id.replace('/', '_').replace('\\', '_')
        return os.path.join(self.schedule_storage_path, f"{safe_source_id}.json")

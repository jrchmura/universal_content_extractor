"""Unit tests for RefreshScheduler."""

import pytest
import os
import tempfile
import shutil
from datetime import datetime, timedelta
from src.scheduling.refresh_scheduler import RefreshScheduler, RefreshCadence


class TestRefreshSchedulerInitialization:
    """Test RefreshScheduler initialization."""
    
    def test_init_creates_schedule_directory(self):
        """Test that initialization creates schedule directory."""
        temp_dir = tempfile.mkdtemp()
        schedule_dir = os.path.join(temp_dir, 'schedules')
        
        try:
            scheduler = RefreshScheduler(schedule_storage_path=schedule_dir)
            assert os.path.exists(schedule_dir)
        finally:
            shutil.rmtree(temp_dir)
    
    def test_default_cadence_is_daily(self):
        """Test that default cadence is DAILY."""
        assert RefreshScheduler.DEFAULT_CADENCE == RefreshCadence.DAILY


class TestCadenceValidation:
    """Test cadence validation."""
    
    def test_validate_cadence_valid_values(self):
        """Test validating valid cadence strings."""
        temp_dir = tempfile.mkdtemp()
        scheduler = RefreshScheduler(schedule_storage_path=temp_dir)
        
        try:
            assert scheduler.validate_cadence('hourly') == RefreshCadence.HOURLY
            assert scheduler.validate_cadence('daily') == RefreshCadence.DAILY
            assert scheduler.validate_cadence('weekly') == RefreshCadence.WEEKLY
            assert scheduler.validate_cadence('monthly') == RefreshCadence.MONTHLY
        finally:
            shutil.rmtree(temp_dir)
    
    def test_validate_cadence_case_insensitive(self):
        """Test that cadence validation is case insensitive."""
        temp_dir = tempfile.mkdtemp()
        scheduler = RefreshScheduler(schedule_storage_path=temp_dir)
        
        try:
            assert scheduler.validate_cadence('DAILY') == RefreshCadence.DAILY
            assert scheduler.validate_cadence('Daily') == RefreshCadence.DAILY
        finally:
            shutil.rmtree(temp_dir)
    
    def test_validate_cadence_invalid_value_raises_error(self):
        """Test that invalid cadence raises ValueError."""
        temp_dir = tempfile.mkdtemp()
        scheduler = RefreshScheduler(schedule_storage_path=temp_dir)
        
        try:
            with pytest.raises(ValueError) as exc_info:
                scheduler.validate_cadence('invalid')
            
            assert 'Invalid refresh_cadence' in str(exc_info.value)
        finally:
            shutil.rmtree(temp_dir)


class TestExtractionTriggering:
    """Test extraction triggering logic."""
    
    def setup_method(self):
        """Set up temporary directory for testing."""
        self.temp_dir = tempfile.mkdtemp()
        self.scheduler = RefreshScheduler(schedule_storage_path=self.temp_dir)
    
    def teardown_method(self):
        """Clean up temporary directory."""
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_should_trigger_extraction_first_time(self):
        """Test that extraction triggers on first run (never extracted before)."""
        should_trigger = self.scheduler.should_trigger_extraction('source-1')
        assert should_trigger is True
    
    def test_should_trigger_extraction_daily_cadence_elapsed(self):
        """Test DAILY cadence trigger after 24 hours."""
        source_id = 'source-daily'
        
        # Record extraction 25 hours ago
        past_time = datetime.now() - timedelta(hours=25)
        self.scheduler.record_extraction(source_id, past_time)
        
        # Should trigger (>24 hours elapsed)
        should_trigger = self.scheduler.should_trigger_extraction(
            source_id,
            RefreshCadence.DAILY
        )
        assert should_trigger is True
    
    def test_should_not_trigger_extraction_daily_cadence_not_elapsed(self):
        """Test DAILY cadence does not trigger before 24 hours."""
        source_id = 'source-daily-recent'
        
        # Record extraction 12 hours ago
        past_time = datetime.now() - timedelta(hours=12)
        self.scheduler.record_extraction(source_id, past_time)
        
        # Should not trigger (<24 hours elapsed)
        should_trigger = self.scheduler.should_trigger_extraction(
            source_id,
            RefreshCadence.DAILY
        )
        assert should_trigger is False
    
    def test_should_trigger_extraction_hourly_cadence(self):
        """Test HOURLY cadence trigger after 1 hour."""
        source_id = 'source-hourly'
        
        # Record extraction 2 hours ago
        past_time = datetime.now() - timedelta(hours=2)
        self.scheduler.record_extraction(source_id, past_time)
        
        # Should trigger (>1 hour elapsed)
        should_trigger = self.scheduler.should_trigger_extraction(
            source_id,
            RefreshCadence.HOURLY
        )
        assert should_trigger is True
    
    def test_should_trigger_extraction_weekly_cadence(self):
        """Test WEEKLY cadence trigger after 7 days."""
        source_id = 'source-weekly'
        
        # Record extraction 8 days ago
        past_time = datetime.now() - timedelta(days=8)
        self.scheduler.record_extraction(source_id, past_time)
        
        # Should trigger (>7 days elapsed)
        should_trigger = self.scheduler.should_trigger_extraction(
            source_id,
            RefreshCadence.WEEKLY
        )
        assert should_trigger is True
    
    def test_should_trigger_extraction_monthly_cadence(self):
        """Test MONTHLY cadence trigger after 30 days."""
        source_id = 'source-monthly'
        
        # Record extraction 31 days ago
        past_time = datetime.now() - timedelta(days=31)
        self.scheduler.record_extraction(source_id, past_time)
        
        # Should trigger (>30 days elapsed)
        should_trigger = self.scheduler.should_trigger_extraction(
            source_id,
            RefreshCadence.MONTHLY
        )
        assert should_trigger is True


class TestExtractionRecording:
    """Test extraction recording."""
    
    def setup_method(self):
        """Set up temporary directory for testing."""
        self.temp_dir = tempfile.mkdtemp()
        self.scheduler = RefreshScheduler(schedule_storage_path=self.temp_dir)
    
    def teardown_method(self):
        """Clean up temporary directory."""
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_record_extraction(self):
        """Test recording extraction timestamp."""
        source_id = 'source-1'
        timestamp = datetime.now()
        
        self.scheduler.record_extraction(source_id, timestamp)
        
        # Verify schedule file created
        schedule_path = self.scheduler._get_schedule_path(source_id)
        assert os.path.exists(schedule_path)
    
    def test_record_extraction_default_timestamp(self):
        """Test recording extraction with default timestamp (now)."""
        source_id = 'source-2'
        
        before = datetime.now()
        self.scheduler.record_extraction(source_id)
        after = datetime.now()
        
        # Load and verify timestamp is between before and after
        last_extraction = self.scheduler._load_last_extraction(source_id)
        assert last_extraction is not None
        assert before <= last_extraction <= after


class TestNextExtractionTime:
    """Test next extraction time calculation."""
    
    def setup_method(self):
        """Set up temporary directory for testing."""
        self.temp_dir = tempfile.mkdtemp()
        self.scheduler = RefreshScheduler(schedule_storage_path=self.temp_dir)
    
    def teardown_method(self):
        """Clean up temporary directory."""
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_get_next_extraction_time_daily(self):
        """Test calculating next extraction time for DAILY cadence."""
        source_id = 'source-daily'
        
        # Record extraction now
        now = datetime.now()
        self.scheduler.record_extraction(source_id, now)
        
        # Get next extraction time
        next_time = self.scheduler.get_next_extraction_time(
            source_id,
            RefreshCadence.DAILY
        )
        
        # Should be 24 hours from now
        expected = now + timedelta(days=1)
        time_diff = abs((next_time - expected).total_seconds())
        assert time_diff < 1  # Within 1 second
    
    def test_get_next_extraction_time_never_extracted(self):
        """Test that next extraction time is None if never extracted."""
        next_time = self.scheduler.get_next_extraction_time('never-extracted')
        assert next_time is None
    
    def test_get_time_until_next_extraction(self):
        """Test calculating seconds until next extraction."""
        source_id = 'source-time-until'
        
        # Record extraction 12 hours ago
        past_time = datetime.now() - timedelta(hours=12)
        self.scheduler.record_extraction(source_id, past_time)
        
        # Get time until next (DAILY cadence)
        time_until = self.scheduler.get_time_until_next_extraction(
            source_id,
            RefreshCadence.DAILY
        )
        
        # Should be approximately 12 hours (43200 seconds)
        assert time_until is not None
        assert 43000 < time_until < 43400  # Allow some tolerance


class TestIndependentSourceScheduling:
    """Test independent scheduling per source."""
    
    def setup_method(self):
        """Set up temporary directory for testing."""
        self.temp_dir = tempfile.mkdtemp()
        self.scheduler = RefreshScheduler(schedule_storage_path=self.temp_dir)
    
    def teardown_method(self):
        """Clean up temporary directory."""
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_independent_schedules_per_source(self):
        """Test that each source has independent schedule."""
        # Record extractions at different times
        time1 = datetime.now() - timedelta(hours=25)
        time2 = datetime.now() - timedelta(hours=12)
        
        self.scheduler.record_extraction('source-A', time1)
        self.scheduler.record_extraction('source-B', time2)
        
        # Source A should trigger (>24 hours)
        assert self.scheduler.should_trigger_extraction('source-A', RefreshCadence.DAILY) is True
        
        # Source B should not trigger (<24 hours)
        assert self.scheduler.should_trigger_extraction('source-B', RefreshCadence.DAILY) is False
    
    def test_get_all_scheduled_sources(self):
        """Test getting all scheduled sources."""
        # Record extractions for multiple sources
        self.scheduler.record_extraction('source-1')
        self.scheduler.record_extraction('source-2')
        self.scheduler.record_extraction('source-3')
        
        # Get all sources
        sources = self.scheduler.get_all_scheduled_sources()
        
        assert len(sources) == 3
        assert 'source-1' in sources
        assert 'source-2' in sources
        assert 'source-3' in sources
    
    def test_delete_schedule(self):
        """Test deleting schedule for a source."""
        source_id = 'source-to-delete'
        
        self.scheduler.record_extraction(source_id)
        schedule_path = self.scheduler._get_schedule_path(source_id)
        
        # Verify exists
        assert os.path.exists(schedule_path)
        
        # Delete
        self.scheduler.delete_schedule(source_id)
        
        # Verify deleted
        assert not os.path.exists(schedule_path)

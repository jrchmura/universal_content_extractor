"""Extraction Engine for retrieving raw content from data sources."""

from typing import Union
from src.connectors import APIConnector, BrowserSessionConnector
from src.connectors.exceptions import ExtractionError
from src.models import ConnectorConfig, RawContent


class ExtractionEngine:
    """
    Retrieves raw content from data sources using configured connectors.
    
    Patent alignment: SEPARATE component from Distillation Engine.
    Outputs unprocessed extracted content only.
    """
    
    def __init__(self, connector: Union[APIConnector, BrowserSessionConnector]):
        """
        Initialize extraction engine with connector.
        
        Args:
            connector: APIConnector or BrowserSessionConnector instance
        """
        self.connector = connector
    
    def extract(self) -> RawContent:
        """
        Extract raw content from configured data source.
        
        Returns:
            RawContent object with unprocessed extracted content
            
        Raises:
            ExtractionError: If extraction fails
        """
        try:
            # For API connector
            if isinstance(self.connector, APIConnector):
                connection = self.connector.connect()
                raw_content = self.connector.extract_content(connection)
                return raw_content
            
            # For Browser Session connector
            elif isinstance(self.connector, BrowserSessionConnector):
                import asyncio
                # Run async browser extraction
                context = asyncio.run(self.connector.attach_to_browser())
                raw_content = asyncio.run(self.connector.extract_rendered_content(context))
                asyncio.run(self.connector.disconnect())
                return raw_content
            
            else:
                raise ExtractionError(f"Unsupported connector type: {type(self.connector)}")
                
        except ExtractionError:
            raise
        except Exception as e:
            raise ExtractionError(f"Extraction failed: {e}")
    
    def apply_extraction_rules(self, raw_content: RawContent) -> RawContent:
        """
        Apply extraction rules to parse raw content.
        
        Note: Extraction rules are already applied by the connectors during
        extraction. This method is provided for additional post-processing
        if needed.
        
        Args:
            raw_content: RawContent object from connector
            
        Returns:
            RawContent object with extraction rules applied
        """
        # Extraction rules are already applied by connectors
        # This method can be extended for additional processing
        return raw_content

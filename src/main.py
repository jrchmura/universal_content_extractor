"""Universal Content Extractor - Main orchestrator."""

import sys
import argparse
from typing import Optional
from src.loaders.yaml_loader import YAMLConfigLoader
from src.pipelines.layer1_pipeline import Layer1Pipeline
from src.pipelines.layer2_pipeline import Layer2Pipeline, Layer2PipelineConfig
from src.pipelines.layer3_pipeline import Layer3Pipeline, Layer3PipelineConfig
from src.models.config import OutputDestinationConfig


class UniversalContentExtractor:
    """
    Main orchestrator for Universal Content Extractor.
    
    Routes to appropriate pipeline based on layer_target in config.
    """
    
    def __init__(self):
        """Initialize Universal Content Extractor."""
        self.config_loader = YAMLConfigLoader()
    
    def run(self, config_path: str, dry_run: bool = False) -> dict:
        """
        Execute extraction pipeline based on config file.
        
        Args:
            config_path: Path to YAML configuration file
            dry_run: If True, validate config without executing
            
        Returns:
            Result dictionary with status and details
        """
        # Load and validate configuration
        try:
            config = self.config_loader.load_config(config_path)
        except Exception as e:
            return {
                'status': 'ERROR',
                'message': f'Configuration error: {str(e)}'
            }
        
        return self.run_with_config(config, dry_run)
    
    def run_with_config(self, config, dry_run: bool = False) -> dict:
        """
        Execute extraction pipeline with a ConnectorConfig object.
        
        Args:
            config: ConnectorConfig object
            dry_run: If True, validate config without executing
            
        Returns:
            Result dictionary with status and details
        """
        # Dry-run mode: validate only
        if dry_run:
            return {
                'status': 'SUCCESS',
                'message': 'Configuration validated successfully',
                'config': {
                    'source_name': config.source_name,
                    'layer_target': config.layer_target,
                    'connector_mode': config.connector_mode.value,
                    'output_destination': config.output_destination.value,
                    'tenant_id': config.tenant_id
                }
            }
        
        # Route to appropriate pipeline based on layer_target
        layer = config.layer_target
        
        try:
            if layer == 1:
                result = self._run_layer1(config)
            elif layer == 2:
                result = self._run_layer2(config)
            elif layer == 3:
                result = self._run_layer3(config)
            else:
                return {
                    'status': 'ERROR',
                    'message': f'Invalid layer_target: {layer}. Must be 1, 2, or 3.'
                }
            
            return {
                'status': result.status,
                'message': result.message,
                'output_path': result.output_path,
                'destination': result.destination.value if hasattr(result, 'destination') else None,
                'confidence_score': result.confidence_score,
                'quality_status': result.quality_status.value
            }
        
        except Exception as e:
            return {
                'status': 'ERROR',
                'message': f'Pipeline execution error: {str(e)}'
            }
    
    def _run_layer1(self, config):
        """Run Layer 1 pipeline."""
        pipeline = Layer1Pipeline(config)
        return pipeline.run()
    
    def _run_layer2(self, config):
        """Run Layer 2 pipeline."""
        # Build Layer 2 config from connector config
        output_config = OutputDestinationConfig(
            destination_type=config.output_destination,
            output_path=config.output_path,
            write_mode=config.write_mode,
            tenant_id=config.tenant_id,
            credentials_ref=config.output_credentials
        )
        
        layer2_config = Layer2PipelineConfig(
            tenant_id=config.tenant_id,
            role_name=config.source_name,  # Use source_name as role_name
            role_scope=f"Role-scoped synthesis for {config.source_name}",
            l1_brains_path=f"/brains/L1/{config.tenant_id}",
            output_destination_config=output_config
        )
        
        pipeline = Layer2Pipeline(layer2_config)
        return pipeline.run()
    
    def _run_layer3(self, config):
        """Run Layer 3 pipeline."""
        # Build Layer 3 config from connector config
        output_config = OutputDestinationConfig(
            destination_type=config.output_destination,
            output_path=config.output_path,
            write_mode=config.write_mode,
            tenant_id=config.tenant_id,
            credentials_ref=config.output_credentials
        )
        
        layer3_config = Layer3PipelineConfig(
            tenant_id=config.tenant_id,
            strategy_domain=config.source_name,  # Use source_name as strategy_domain
            l2_brains_path=f"/brains/L2/{config.tenant_id}",
            output_destination_config=output_config
        )
        
        pipeline = Layer3Pipeline(layer3_config)
        return pipeline.run()


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description='Universal Content Extractor - Transform any URL into distilled intelligence',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Direct URL mode (simple)
  python src/main.py https://example.com
  python src/main.py "https://www.google.com/search?q=ai"
  python src/main.py https://docs.quicksuite.ai --deep --depth 2
  python src/main.py https://example.com --browser --out ./my-brains/
  
  # Config file mode (advanced)
  python src/main.py --config examples/local_output_demo.yaml
  python src/main.py --config examples/google_drive_l1_demo.yaml --dry-run
        """
    )
    
    # Positional argument for direct URL mode
    parser.add_argument(
        'url',
        nargs='?',
        help='Direct URL to extract (e.g., https://example.com)'
    )
    
    # Config file mode
    parser.add_argument(
        '--config',
        help='Path to YAML configuration file'
    )
    
    # Direct URL mode options
    parser.add_argument(
        '--deep',
        action='store_true',
        help='Enable deep crawl mode (follow sub-links)'
    )
    
    parser.add_argument(
        '--depth',
        type=int,
        default=1,
        help='Maximum crawl depth (default: 1, max: 3)'
    )
    
    parser.add_argument(
        '--out',
        default='./output/',
        help='Output directory (default: ./output/)'
    )
    
    parser.add_argument(
        '--browser',
        action='store_true',
        help='Force browser session mode for JavaScript-heavy pages'
    )
    
    # Common options
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Validate configuration without executing pipeline'
    )
    
    args = parser.parse_args()
    
    # Determine mode: direct URL or config file
    if args.url:
        # Direct URL mode - build config from URL and flags
        config = _build_config_from_url(args)
        config_path = None
    elif args.config:
        # Config file mode - load from YAML
        config = None
        config_path = args.config
    else:
        parser.print_help()
        print("\nError: Provide either a URL or --config file")
        sys.exit(1)
    
    # Create and run extractor
    extractor = UniversalContentExtractor()
    
    if config:
        # Direct URL mode - run with built config
        result = extractor.run_with_config(config, dry_run=args.dry_run)
    else:
        # Config file mode - run with config path
        result = extractor.run(config_path, dry_run=args.dry_run)
    
    # Print result
    print(f"\nStatus: {result['status']}")
    print(f"Message: {result['message']}")
    
    if result['status'] != 'ERROR' and not args.dry_run:
        if 'output_path' in result and result['output_path']:
            print(f"Output Path: {result['output_path']}")
        if 'confidence_score' in result:
            print(f"Confidence Score: {result['confidence_score']:.2f}")
        if 'quality_status' in result:
            print(f"Quality Status: {result['quality_status']}")
    
    # Exit with appropriate code
    sys.exit(0 if result['status'] in ['SUCCESS', 'PARTIAL', 'SKIPPED'] else 1)


def _build_config_from_url(args) -> 'ConnectorConfig':
    """
    Build ConnectorConfig from direct URL and CLI flags.
    
    Smart defaults:
    - connector_mode: api (try first) or browser_session (if --browser flag)
    - output_destination: local
    - output_path: ./output/ (or custom via --out)
    - write_mode: versioned
    - crawl_mode: single (or deep if --deep flag)
    - layer_target: 1
    """
    from src.models import ConnectorConfig, ConnectorMode, AuthMethod, DestinationType, WriteMode, RefreshCadence
    
    # Determine connector mode
    if args.browser:
        connector_mode = ConnectorMode.BROWSER_SESSION
        browser_type = 'chrome'  # Default to Chrome
    else:
        connector_mode = ConnectorMode.API
        browser_type = None
    
    # Determine crawl mode
    crawl_mode = 'deep' if args.deep else 'single'
    
    # Generate source name from URL
    from urllib.parse import urlparse
    parsed = urlparse(args.url)
    source_name = parsed.netloc.replace('.', '-') or 'extracted-content'
    
    # Build config
    config = ConnectorConfig(
        source_name=source_name,
        connector_mode=connector_mode,
        target_url=args.url,
        auth_method=AuthMethod.NONE,
        extraction_rules=[{'type': 'css_selector', 'selector': 'body', 'extract': 'text'}],
        tenant_id='cli-user',
        layer_target=1,
        output_destination=DestinationType.LOCAL_FILESYSTEM,
        output_path=args.out,
        write_mode=WriteMode.VERSIONED,
        refresh_cadence=RefreshCadence.DAILY,
        browser=browser_type,
        crawl_mode=crawl_mode,
        max_depth=min(args.depth, 3),  # Cap at 3
        stay_on_domain=True,
        extract_links_by_type='all',
        max_pages=10,
        concurrent_crawl=True if args.deep else False,
        max_concurrent=3,
    )
    
    return config


if __name__ == '__main__':
    main()

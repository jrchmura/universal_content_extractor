"""CLI entry point for Universal Content Extractor."""

import sys
import argparse
from src.main import UniversalContentExtractor


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description='Universal Content Extractor - Transform data sources into distilled intelligence',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run Layer 1 extraction
  python -m uce --config examples/google_drive_l1_demo.yaml
  
  # Validate configuration without executing
  python -m uce --config examples/google_drive_l1_demo.yaml --dry-run
  
  # Run Layer 2 synthesis
  python -m uce --config examples/google_drive_l2_role_brain.yaml
        """
    )
    
    parser.add_argument(
        '--config',
        required=True,
        help='Path to YAML configuration file'
    )
    
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Validate configuration without executing pipeline'
    )
    
    args = parser.parse_args()
    
    # Create and run extractor
    extractor = UniversalContentExtractor()
    result = extractor.run(args.config, dry_run=args.dry_run)
    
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


if __name__ == '__main__':
    main()

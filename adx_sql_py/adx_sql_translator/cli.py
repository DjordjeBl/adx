"""
Command-line interface for the ADX to SQL translator.
"""

import sys
import logging
import click
from pathlib import Path
from typing import Optional

from adx_sql_translator import translate_kql_to_sql
from adx_sql_translator.exceptions import KQLParseError, TranslationError

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@click.group()
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose logging')
@click.option('--quiet', '-q', is_flag=True, help='Suppress all output except errors')
@click.pass_context
def cli(ctx, verbose, quiet):
    """ADX to SQL Translator - Convert KQL queries to SQL."""
    ctx.ensure_object(dict)
    
    # Set logging level
    if verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    elif quiet:
        logging.getLogger().setLevel(logging.ERROR)
    else:
        logging.getLogger().setLevel(logging.INFO)


@cli.command()
@click.argument('input_file', type=click.Path(exists=True, readable=True), required=False)
@click.option('--output', '-o', type=click.Path(writable=True), help='Output file path')
@click.option('--dialect', '-d', default='standard',
              type=click.Choice(['standard', 'postgresql', 'mysql', 'mssql']),
              help='SQL dialect to use')
@click.option('--interactive', '-i', is_flag=True, help='Interactive mode')
def translate(input_file: Optional[str], output: Optional[str], dialect: str, interactive: bool):
    """
    Translate a KQL query to SQL.
    
    If INPUT_FILE is not provided or is '-', reads from stdin.
    """
    try:
        # Interactive mode
        if interactive:
            _interactive_mode(dialect)
            return
        
        # Read input
        if input_file is None or input_file == '-':
            click.echo("Enter KQL query (press Ctrl+D when done):", err=True)
            kql_query = sys.stdin.read()
        else:
            with open(input_file, 'r', encoding='utf-8') as f:
                kql_query = f.read()
        
        if not kql_query.strip():
            click.echo("Error: Empty query", err=True)
            sys.exit(1)
        
        # Translate
        logger.debug(f"Translating KQL query with dialect: {dialect}")
        sql_query = translate_kql_to_sql(kql_query, dialect=dialect)
        
        # Write output
        if output:
            with open(output, 'w', encoding='utf-8') as f:
                f.write(sql_query)
            click.echo(f"SQL query written to {output}", err=True)
        else:
            click.echo(sql_query)
            
    except KQLParseError as e:
        click.echo(f"Parse Error: {e}", err=True)
        sys.exit(1)
    except TranslationError as e:
        click.echo(f"Translation Error: {e}", err=True)
        sys.exit(1)
    except Exception as e:
        logger.exception("Unexpected error")
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option('--dialect', '-d', default='standard',
              type=click.Choice(['standard', 'postgresql', 'mysql', 'mssql']),
              help='SQL dialect to use')
def interactive(dialect: str):
    """Start interactive translation mode."""
    _interactive_mode(dialect)


def _interactive_mode(dialect: str):
    """Run interactive translation mode."""
    click.echo("ADX to SQL Translator - Interactive Mode")
    click.echo("Enter KQL queries (type 'exit' or 'quit' to exit)")
    click.echo("=" * 50)
    
    while True:
        try:
            # Read multi-line input
            lines = []
            click.echo("\nKQL> ", nl=False)
            
            while True:
                try:
                    line = input()
                    if not line.strip():
                        break
                    lines.append(line)
                except EOFError:
                    break
            
            kql_query = '\n'.join(lines).strip()
            
            if not kql_query or kql_query.lower() in ['exit', 'quit', 'q']:
                click.echo("Goodbye!")
                break
            
            # Translate
            sql_query = translate_kql_to_sql(kql_query, dialect=dialect)
            
            click.echo("\nSQL:")
            click.echo("-" * 50)
            click.echo(sql_query)
            click.echo("-" * 50)
            
        except KeyboardInterrupt:
            click.echo("\n\nGoodbye!")
            break
        except KQLParseError as e:
            click.echo(f"Parse Error: {e}", err=True)
        except TranslationError as e:
            click.echo(f"Translation Error: {e}", err=True)
        except Exception as e:
            logger.exception("Unexpected error")
            click.echo(f"Error: {e}", err=True)


@cli.command()
@click.argument('input_file', type=click.Path(exists=True, readable=True))
@click.argument('output_file', type=click.Path(writable=True))
@click.option('--dialect', '-d', default='standard',
              type=click.Choice(['standard', 'postgresql', 'mysql', 'mssql']),
              help='SQL dialect to use')
@click.option('--error-file', '-e', type=click.Path(writable=True),
              help='File to write failed queries to')
@click.option('--workers', '-w', default=4, type=int,
              help='Number of parallel workers (default: 4)')
@click.option('--format', '-f', default='auto',
              type=click.Choice(['auto', 'json', 'csv', 'txt']),
              help='Output format (auto-detect from extension if auto)')
def batch(input_file: str, output_file: str, dialect: str, error_file: Optional[str],
          workers: int, format: str):
    """
    Process a batch of KQL queries from a file.
    
    Input file can be:
    - JSON: Array of {"id": "...", "kql": "..."} objects
    - CSV: File with 'id' and 'kql' columns
    - TXT: One query per line
    
    Output format matches input format unless specified.
    """
    from adx_sql_translator.batch import process_batch
    import sys
    
    def progress_callback(processed, total, current_query):
        """Progress callback for batch processing."""
        percent = (processed / total * 100) if total > 0 else 0
        query_id = current_query.get('id', 'unknown')
        click.echo(f"\rProgress: {processed}/{total} ({percent:.1f}%) - Processing: {query_id}", 
                  nl=False, err=True)
        sys.stderr.flush()
    
    try:
        click.echo(f"Processing batch from {input_file}...", err=True)
        stats = process_batch(
            input_file=input_file,
            output_file=output_file,
            dialect=dialect,
            error_file=error_file,
            max_workers=workers,
            progress_callback=progress_callback
        )
        
        click.echo("\n" + "=" * 60, err=True)
        click.echo("Batch Processing Complete", err=True)
        click.echo("=" * 60, err=True)
        click.echo(f"Total queries: {stats['total']}", err=True)
        click.echo(f"Succeeded: {stats['succeeded']} ({stats['succeeded']/stats['total']*100:.1f}%)", err=True)
        click.echo(f"Failed: {stats['failed']} ({stats['failed']/stats['total']*100:.1f}%)", err=True)
        click.echo(f"Duration: {stats['duration_seconds']:.2f} seconds", err=True)
        click.echo(f"Average time: {stats['average_time_ms']:.2f} ms per query", err=True)
        click.echo(f"Results written to: {output_file}", err=True)
        
        if error_file and stats['failed'] > 0:
            click.echo(f"Errors written to: {error_file}", err=True)
        
    except Exception as e:
        logger.exception("Batch processing error")
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command()
def version():
    """Show version information."""
    from adx_sql_translator import __version__
    click.echo(f"ADX to SQL Translator version {__version__}")


def main():
    """Main entry point for the CLI."""
    cli()


if __name__ == '__main__':
    main()


import json
from pathlib import Path


def export_results(
    partition_result: dict,
    path_accept: str | Path,
    path_quarantine: str | Path
) -> None:
    """Exports partitioned results into UTF-8 JSON encoded files
    Replaces existing files if already exists.
    Destination directories must already exist.

    Args:
        partition_result: Dictionary containing accepted and quarantined records.
            'source':
            'accepted_records':
            'quarantined_records':
        path_accept: json file path where we want to write accepted transactions
        path_quarantine: json file path where we want to write our quarantined records

    Raises:
        OSError: if a file cannot be opened or written.
    """
    with open(file=path_accept,mode='w',encoding='utf-8') as file:
        json.dump(partition_result['accepted_records'],file,indent=4)

    with open(file=path_quarantine,mode='w',encoding='utf-8') as file:
        json.dump(partition_result['quarantined_records'],file,indent=4)

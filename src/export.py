import json

# takes partitioned data from partition_transactions and writes results of accepted and rejected to quarantine and accepted files
def export_results(partition_result,path_accept,path_quarantine):
    with open(file=path_accept,mode='w',encoding='utf-8') as file:
        json.dump(partition_result['accepted_records'],file,indent=4)

    with open(file=path_quarantine,mode='w',encoding='utf-8') as file:
        json.dump(partition_result['quarantined_records'],file,indent=4)
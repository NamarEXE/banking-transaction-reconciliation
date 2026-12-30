from data_quality import find_duplicate_transactions
from validation import validate_transaction

import json

# partition transactions checking duplicates and validy 
#returns a dictionary with keys:values of source:source_name, accepted_records:list of valid transactions and quarantine_records:list of dictionaries{source:source_name,transaction:transaction dict{} and reasons:list of rejection reasons}
def partition_transactions(transactions, source_name):
    accepted_records=[]
    quarantined_records=[]

    # find duplicate transactions and store transaction_ids in a list
    duplicateskeys = find_duplicate_transactions(transactions).keys()
    
    for transaction in transactions:
        reasons = []
        # check transaction is dict and get transaction_id
        if isinstance(transaction, dict):
            transaction_id = transaction.get('transaction_id')
        else:
            transaction_id = None

        # check transaction_id is string and not empty
        if (isinstance(transaction_id, str) and transaction_id.strip()):
            # check valid transaction
            if(validate_transaction(transaction)):
                # check if transaction is not duplicate else accepted.append()
                if transaction_id in duplicateskeys:
                    quarantined_records.append({
                    'source':source_name,
                    'record':transaction,
                    'reasons':['DUPLICATE_TRANSACTION_ID']
                })
                else:
                    accepted_records.append(transaction)
            # else invalid transaction:
            else:
                reasons.append('SCHEMA_INVALID')
                # if in duplicate keys add another reason
                if transaction_id in duplicateskeys:
                    reasons.append('DUPLICATE_TRANSACTION_ID')

                # append to quarantined_records
                quarantine_format = {
                                'source':source_name,
                                'record':transaction,
                                'reasons':reasons
                            }
                quarantined_records.append(quarantine_format)
        # if transaction_id is not string or is empty schema is invalid
        else:
            quarantine_format = {
            'source':source_name,
            'record':transaction,
            'reasons':['SCHEMA_INVALID']
            }
            quarantined_records.append(quarantine_format)

    # return dict of source, accepted_records list and quarantined_records list
    output = {'source':source_name,
              'accepted_records':accepted_records,
              'quarantined_records':quarantined_records
              }

    assert (
    len(accepted_records) + len(quarantined_records)
    == len(transactions)
    ), "Record counts do not reconcile"
    
    return output


# takes partioned data from partition_transactions and writes results of accepted and rejected to quarantine and accepted files
def export_results(partion_result,path_accept,path_quarantine):
    with open(file=path_accept,mode='w',encoding='utf-8') as file:
        json.dump(partion_result['accepted_records'],file,indent=4)

    with open(file=path_quarantine,mode='w',encoding='utf-8') as file:
        json.dump(partion_result['quarantined_records'],file,indent=4)
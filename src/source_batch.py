from dataclasses import dataclass
import string


@dataclass(frozen=True)
class PreparedSourceBatch:
    """Represents an ingested and partitioned source batch ready for database loading."""
    source_system: str
    filename: str
    source_sha256: str
    total_records: int
    accepted_records: list[dict]
    quarantined_records: list[dict]

    def __post_init__(self):
        if not(isinstance(self.source_system,str)):
            raise TypeError('source_system is not string type')

        if (self.source_system not in ('BANK','PAYMENT')):
            raise ValueError('source system value INVALID')

        if not(isinstance(self.filename,str)):
            raise TypeError('filename is not of type string')

        if(self.filename.strip()=='' or len(self.filename)>255):
            raise ValueError('filename value is INVALID')

        if not(isinstance(self.source_sha256,str)):
            raise TypeError('source_sha256 is not of type string')

        if(len(self.source_sha256)!=64 or not(all(character in string.hexdigits for character in self.source_sha256))):
            raise ValueError('source_sha256 is INVALID')

        if not(isinstance(self.total_records,int)):
            raise TypeError('total_records is not of type int')

        if (isinstance(self.total_records,bool)):
            raise TypeError('total_records is of type Boolean')

        if (self.total_records < 0):
            raise ValueError('total_records is INVALID')

        if not(isinstance(self.accepted_records,list)):
            raise TypeError('accepted_records is not of type list')

        for record in self.accepted_records:
            if not(isinstance(record,dict)):
                raise TypeError('values inside accepted_records list are not all dict')

        if not(isinstance(self.quarantined_records,list)):
            raise TypeError('quarantined_records is not of type list')

        for record in self.quarantined_records:
            if not(isinstance(record,dict)):
                raise TypeError('values inside quarantined_records list are not all dict')

        if(self.total_records != (len(self.quarantined_records)+len(self.accepted_records))):
            raise ValueError(f'total_records does not match total count of accepted_records and quarantined_records. total records: {self.total_records}, quarantine_records: {len(self.quarantined_records)}, accepted_records:  {len(self.accepted_records)}')
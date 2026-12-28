from backend.pricing import QuoteRequest, calculate
import pytest

def fixture():
    return {'products':{'x':{'productFamily':'Compute Instance','attributes':{'instanceType':'t3.micro','operatingSystem':'Linux','tenancy':'Shared','preInstalledSw':'NA','capacitystatus':'Used','operation':'RunInstances','usagetype':'BoxUsage:t3.micro'}}},'terms':{'OnDemand':{'x':{'term':{'priceDimensions':{'d':{'unit':'Hrs','beginRange':'0','endRange':'Inf','pricePerUnit':{'USD':'0.02'}}}}}}}}
def test_quote():
    q=QuoteRequest(region='us-east-1',kind='ec2',usage=100)
    assert calculate(q,fixture())['estimated_cost']=='2.00'
def test_missing():
    q=QuoteRequest(region='us-east-1',kind='ec2',usage=100,instance_type='m5.large')
    with pytest.raises(ValueError): calculate(q,fixture())

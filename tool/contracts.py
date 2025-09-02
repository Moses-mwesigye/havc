from __future__ import print_function
import os
import json
import sched
import time
from subprocess import Popen, PIPE, STDOUT
from typing import Any, Dict, Optional

# Robust web3 import
try:
    from web3 import Web3  # type: ignore[import]
except ImportError:
    Web3 = None
    print("Warning: web3 package is not installed. Some blockchain features will not work.")

# Robust sha3/keccak fallback
try:
    import sha3  # type: ignore[import]
    keccak_256 = sha3.keccak_256
except ImportError:
    try:
        from Crypto.Hash import keccak  # type: ignore[import]
        def keccak_256():
            return keccak.new(digest_bits=256)
    except ImportError:
        keccak_256 = None
        print("Warning: Neither sha3 nor pycryptodome is installed. keccak_256 will not work.")

# Robust rlp import
try:
    import rlp  # type: ignore[import]
except ImportError:
    rlp = None  # rlp is only needed for predict_contract_address
    print("Warning: rlp package is not installed. Contract address prediction will not work.")

from values import MyGlobals
from blockchain import *


def compile_contract(filename: str) -> None:
    """
    Compile a Solidity contract from the given file using solc.
    """
    print(f'\033[1m[ ] Compiling Solidity contract from the file {filename} ... \033[0m', end='')
    if not os.path.isfile(filename):
        print(f'\033[91m[-] Contract file {filename} does NOT exist\033[0m')
        return
    with open(filename, 'r') as myfile:
        code = myfile.read()
    p = Popen(['solc', '--bin', '--abi', '-o', 'out', filename, '--overwrite'], stdout=PIPE, stdin=PIPE, stderr=STDOUT)
    solo = ''
    while p.poll() is None:
        l = p.stdout.readline()
        solo += l.decode() if isinstance(l, bytes) else l
    if 'Error' in solo:
        print(solo)
        print('\033[91m[-] Cannot compile the contract \033[0m')
        exit(1)
    p.wait()
    print('\033[92m Done \033[0m')



def get_function_hashes(contract: str) -> Dict[str, str]:
    """
    Get function signature hashes from the contract ABI.
    """
    if Web3 is None:
        print("Web3 is not available.")
        return {}
    with open(f'out/{contract}.abi', 'r') as f:
        data = json.load(f)
    fhashes = {}
    for d in data:
        if d.get('type') == 'function':
            hs = d.get('name', '') + '('
            hs += ','.join(i['type'] for i in d.get('inputs', []))
            hs += ')'
            hash_op = Web3.keccak(text=hs).hex() if hasattr(Web3, 'keccak') else Web3.sha3(hs.encode('utf-8'), encoding='bytes').hex()
            fhashes[hash_op[2:10]] = hs
    return fhashes




def deploy_contract(filename: str, etherbase: str, rawcode: bool = False) -> Optional[str]:
    """
    Deploy a contract to the blockchain.
    """
    if rawcode:
        with open(filename, 'r') as myfile:
            byt = myfile.read()
        filename_write_address = os.path.basename(filename) + '.address'
    else:
        filename_abi = os.path.basename(filename) + '.abi'
        filename_bin = os.path.basename(filename) + '.bin'
        filename_write_address = os.path.basename(filename) + '.address'
        with open(f'./out/{filename_abi}', 'r') as myfile:
            abi = myfile.read()
        with open(f'./out/{filename_bin}', 'r') as myfile:
            byt = myfile.read()
        if not abi or not byt:
            print(f'\033[91m[-] Some of the files is missing or empty: |{filename_abi}|={len(abi)}  |{filename_bin}|={len(byt)}\033[0m')
            print('The contracts have NOT been deployed\033[0m')
            return None
        abi = json.loads(abi)
    print('\033[1m[ ] Deploying contract \033[0m', end='')
    MyGlobals.web3.personal.unlockAccount(etherbase, '1', 15000)
    try:
        tx_hash = MyGlobals.web3.eth.sendTransaction({
            'from': etherbase,
            'data': ('0x' if not byt.startswith('0x') else '') + byt,
            'gas': 6000000
        })
    except Exception as e:
        print(f"Exception: {e}")
        return None
    global s
    s = sched.scheduler(time.time, time.sleep)
    s.enter(1, 1, confirm_contract, (tx_hash,))
    s.run()
    print(f'\033[92m confirmed at address: {contract_address} \033[0m')
    fullcode = MyGlobals.web3.eth.getCode(contract_address)
    print(f'\033[1m[ ] Contract code length on the blockchain : \033[0m \033[92m  {len(fullcode)}  : {fullcode[:30]}... \033[0m')
    with open(f'./out/{filename_write_address}', 'w') as f:
        f.write(contract_address)
    print(f'\033[1m[ ] Contract address saved in file: \033[0m\033[92m./out/{filename_write_address} \033[0m')
    return contract_address



def confirm_contract(transaction_creation_hash: Any) -> None:
    """
    Confirm contract deployment by checking the transaction receipt.
    """
    print('.', end="", flush=True)
    global contract_address
    receipt = MyGlobals.web3.eth.getTransactionReceipt(transaction_creation_hash)
    if receipt is not None:
        contract_address = receipt['contractAddress']
        return
    s.enter(1, 1, confirm_contract, (transaction_creation_hash,))



def rlp_encode(input: Any) -> str:
    """
    Encode input using RLP encoding (legacy, not used if rlp package is available).
    """
    if isinstance(input, str):
        if len(input) == 1 and ord(input) < 0x80:
            return input
        else:
            return encode_length(len(input), 0x80) + input
    elif isinstance(input, list):
        output = ''
        for item in input:
            output += rlp_encode(item)
        return encode_length(len(output), 0xc0) + output


def encode_length(L: int, offset: int) -> str:
    if L < 56:
        return chr(L + offset)
    elif L < 256 ** 8:
        BL = to_binary(L)
        return chr(len(BL) + offset + 55) + BL
    else:
        raise Exception("input too long")


def to_binary(x: int) -> str:
    if x == 0:
        return ''
    else:
        return to_binary(int(x / 256)) + chr(x % 256)


def normalize_address(x: str, allow_blank: bool = False) -> bytes:
    """
    Normalize an Ethereum address string to bytes.
    """
    if allow_blank and x == '':
        return b''
    if len(x) in (42, 50) and x[:2] == '0x':
        x = x[2:]
    if len(x) in (40, 48):
        x = bytes.fromhex(x)
    if len(x) == 24:
        assert len(x) == 24 and keccak_256(x[:20]).digest()[:4] == x[-4:]
        x = x[:20]
    if len(x) != 20:
        raise Exception(f"Invalid address format: {x!r}")
    return x


def predict_contract_address(accountAddress: str) -> str:
    """
    Predict the address of a contract to be deployed from the given account.
    """
    nonce = int(MyGlobals.web3.eth.getTransactionCount(accountAddress))
    if rlp is not None:
        adr = Web3.keccak(rlp.encode([normalize_address(accountAddress), nonce])).hex()[-40:]
        return '0x' + adr
    else:
        raise ImportError("rlp package is required for contract address prediction.")




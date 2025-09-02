
from web3 import Web3, HTTPProvider  # type: ignore[import]
import subprocess
import signal
import time
import sys
import os
from values import MyGlobals

def start_private_chain(chain: str, etherbase: str, debug: bool = False) -> subprocess.Popen:
    """Start a private Ethereum blockchain for testing purposes."""
    with open(os.devnull, 'w') as devnull:
        if chain != 'remptychain':
            # Remove previous blockchain
            pr = subprocess.Popen(['rm', '-rf', f'./blockchains/{chain}'])
            pr.wait()

            # Init new blockchain
            if debug:
                pr = subprocess.Popen(['geth', '--datadir', f'./blockchains/{chain}', 'init', './blockchains/genesis.json'])
            else:
                pr = subprocess.Popen(['geth', '--datadir', f'./blockchains/{chain}', 'init', './blockchains/genesis.json'], stdout=devnull, stderr=devnull)
            pr.wait()

            # Copy the accounts
            pr = subprocess.Popen(['cp', '-r', './blockchains/remptychain/keystore', f'./blockchains/{chain}/'])
            pr.wait()

        provider_url = f"http://127.0.0.1:{MyGlobals.port_number}"
        if Web3(HTTPProvider(provider_url)).isConnected():
            print(f'\033[91m[-] Some blockchain is active, killing it... \033[0m', end='')
            kill_active_blockchain()
            if not Web3(HTTPProvider(provider_url)).isConnected():
                print(f'\033[92m Killed \033[0m')
            else:
                print('Cannot kill')

        print(f'\033[1m[ ] Connecting to PRIVATE blockchain {chain}  \033[0m', end='')
        if debug:
            pro = subprocess.Popen([
                'geth', '--rpc', '--rpccorsdomain', '"*"', '--rpcapi="db,eth,net,web3,personal,web3"',
                '--rpcport', MyGlobals.port_number, '--datadir', f'blockchains/{chain}', '--networkid', '123',
                '--mine', '--minerthreads=1', f'--etherbase={MyGlobals.etherbase_account}'
            ])
        else:
            pro = subprocess.Popen([
                'geth', '--rpc', '--rpccorsdomain', '"*"', '--rpcapi="db,eth,net,web3,personal,web3"',
                '--rpcport', MyGlobals.port_number, '--datadir', f'blockchains/{chain}', '--networkid', '123',
                '--mine', '--minerthreads=1', f'--etherbase={MyGlobals.etherbase_account}'
            ], stdout=devnull, stderr=devnull)

        MyGlobals.web3 = Web3(HTTPProvider(provider_url))
        while not MyGlobals.web3.isConnected():
            print('', end='.')
            if MyGlobals.exec_as_script:
                sys.stdout.flush()
            time.sleep(1)

        if MyGlobals.web3.isConnected():
            print(f'\033[92m ESTABLISHED \033[0m')
        else:
            print(f'\033[93m[-] Connection failed. Exiting\033[0m')
            exit(2)
        return pro



def kill_active_blockchain() -> None:
    """Kill any active blockchain process using the configured port."""
    with open(os.devnull, 'w') as devnull:
        p = subprocess.Popen(['fuser', f"{MyGlobals.port_number}/tcp"], stdout=subprocess.PIPE, stderr=devnull)
        out, _ = p.communicate()
        for line in out.splitlines():
            pid = int(line.split(None, 1)[0])
            os.kill(pid, signal.SIGKILL)
            time.sleep(0.5)

        p = subprocess.Popen(['lsof', '-t', '-i', f"tcp:{MyGlobals.port_number}"], stdout=subprocess.PIPE, stderr=devnull)
        out, _ = p.communicate()
        for line in out.splitlines():
            pid = int(line.split(None, 1)[0])
            p2 = subprocess.Popen(['ps', '-p', str(pid)], stdout=subprocess.PIPE, stderr=devnull)
            out2, _ = p2.communicate()
            if out2.decode().find('datadir') >= 0:
                os.kill(pid, signal.SIGKILL)
            time.sleep(1)



def execute_transactions(txs: list[dict]) -> int:
    """Unlock accounts and send transactions, returning the total wei used."""
    count = 0
    weiused = 0
    for tx in txs:
        MyGlobals.web3.personal.unlockAccount(tx['from'], '1', 15000)
        try:
            tx_hash = MyGlobals.web3.eth.sendTransaction(tx)
            while MyGlobals.web3.eth.getTransaction(tx_hash)['blockNumber'] is None:
                print('.', end='')
                if MyGlobals.exec_as_script:
                    sys.stdout.flush()
                time.sleep(1)
            print(f' tx[{count}] mined ', end='')
            receipt = MyGlobals.web3.eth.getTransactionReceipt(tx_hash)
            weiused += receipt['gasUsed'] * MyGlobals.web3.eth.getTransaction(tx_hash)['gasPrice']
        except Exception as e:
            print(f"Exception: {e}")
        count += 1
    return weiused







# todo list

1. write the readme
2. write the rest of the todo list

Messages submitted to the ledger will be checked for the validity of the public key and signature provided. A public key gets assigned to an account by the first message sent to the ledger from that account. Additional public keys will be able to be registered with messages like ``alice@web.jackys.club registers public key {pubkey}`` though there is currently not a way to submit such a message. If someone else tries to use a name that you've already used, then the fact that they won't be able to sign a message with the public key you had used before will mark their message as invalid.
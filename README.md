# web.jackys.club

Messages submitted to the ledger will be checked for the validity of the public key and signature provided. A public key gets assigned to an account by the first message sent to the ledger from that account. Additional public keys will be able to be registered with messages like ``alice@web.jackys.club registers public key {pubkey}`` though there is currently not a way to submit such a message. If someone else tries to use a name that you've already used, then the fact that they won't be able to sign a message with the public key you had used before will mark their message as invalid.

Future plans:
    A way to label a URL as one of several categories
    A tool that looks through n degrees of separation in the Web of Trust and gathers all labelings of URLs in that local network
    A browser extension that shows how websites are labeled within that network, and that lets users submit labels as they browse (this will be a separate repository)
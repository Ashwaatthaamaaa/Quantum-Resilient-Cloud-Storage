# Keys Directory

This directory stores the Kyber cryptographic keypair used for post-quantum key encapsulation.

## Files

- `kyber.pub` - Kyber public key (generated at runtime)
- `kyber.priv` - Kyber private key (generated at runtime)
- `kyber_old_*.{pub,priv}` - Backup keys from rotation (timestamped)

## ⚠️ Security Warnings

### Demo Configuration (Current)
- **Keys are stored UNENCRYPTED on disk**
- This is acceptable for local demos and testing only
- **NEVER use this configuration in production**

### Backup Instructions

To backup your keys:

```bash
# Create backup
cp keys/kyber.pub keys/backup_kyber_$(date +%Y%m%d).pub
cp keys/kyber.priv keys/backup_kyber_$(date +%Y%m%d).priv

# Store backups securely (encrypt them!)
gpg -c keys/backup_kyber_*.priv
```

### Key Loss = Data Loss

⚠️ **CRITICAL**: If you lose the private key (`kyber.priv`), all files encrypted with it become **permanently unrecoverable**.

Always maintain secure backups of your private keys.

## Production Recommendations

For production deployments, implement:

1. **Hardware Security Module (HSM)** - Store keys in tamper-resistant hardware
2. **Key Management Service (KMS)** - Use AWS KMS, Azure Key Vault, or HashiCorp Vault
3. **Passphrase Protection** - Encrypt private keys with strong passphrases
4. **Access Control** - Restrict file system permissions (chmod 600)
5. **Audit Logging** - Log all key access and usage

## Key Rotation

When rotating keys using `/api/keys/rotate`:

- Old keys are automatically backed up with timestamp suffix
- New files will use the new key
- Old files still require the old private key for decryption
- Keep old keys until all files are re-encrypted or no longer needed

## File Permissions (Unix/Linux)

```bash
chmod 600 keys/kyber.priv  # Owner read/write only
chmod 644 keys/kyber.pub   # Public key can be world-readable



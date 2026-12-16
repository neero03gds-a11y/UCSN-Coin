#include <crypto/ethash/include/ethash/progpow.hpp>
#include <cstring>

// Epoch-zero lab vectors only. Thread-safe static initialization.
extern "C" int q15_kawpow(unsigned height, const uint8_t* header, uint64_t nonce,
                          uint8_t* mix, uint8_t* digest)
{
    if (height >= ethash::epoch_length)
        return 0;
    static const auto context = ethash::create_epoch_context(0);
    if (!context)
        return 0;
    const auto proof = progpow::hash(*context, height, ethash::hash256_from_bytes(header), nonce);
    std::memcpy(mix, proof.mix_hash.bytes, 32);
    std::memcpy(digest, proof.final_hash.bytes, 32);
    return 1;
}

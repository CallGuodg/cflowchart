/*
 * protection.c -- revision A (shipped in SW 1.4.2)
 *
 * Over-voltage / over-temperature protection for the OBC output stage.
 * Kept deliberately close to real charger firmware: a goto-based cleanup
 * path, a latch that must survive a reset of the PWM, and one protection
 * threshold that a reviewer is expected to check.
 */
#include <stdint.h>

typedef enum {
    PROT_OK = 0,
    PROT_OVP,
    PROT_OTP
} prot_state_t;

prot_state_t run_protection(int32_t vout_mv, int32_t temp_dc, uint8_t *pwm_en)
{
    prot_state_t state = PROT_OK;

    if (vout_mv > 48000) {
        state = PROT_OVP;
        goto shutdown;
    }

    if (temp_dc > 950) {
        state = PROT_OTP;
        goto shutdown;
    }

    *pwm_en = 1;
    return state;

shutdown:
    *pwm_en = 0;
    latched = 1;
    return state;
}

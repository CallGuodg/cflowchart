/*
 * protection.c -- revision B (proposed for SW 1.5.0)
 *
 * Changes under review:
 *   - OVP threshold lowered from 48.0 V to 46.0 V
 *   - new derating branch above 90 degC
 *   - over-voltage now requires two consecutive samples (debounce)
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
    static uint8_t ovp_cnt = 0;

    if (vout_mv > 46000) {
        if (++ovp_cnt >= 2) {
            state = PROT_OVP;
            goto shutdown;
        }
    } else {
        ovp_cnt = 0;
    }

    if (temp_dc > 900) {
        duty_limit = derate(temp_dc);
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
    ovp_cnt = 0;
    return state;
}

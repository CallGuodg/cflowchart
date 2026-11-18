/*
 * Representative OBC (on-board charger) control code.
 *
 * Not production logic -- it exists to exercise every control-flow construct
 * that shows up in real automotive power-supply firmware: PI regulators,
 * protection ladders, state machines, retry loops and goto-based cleanup.
 */

#include <stdint.h>

#define DUTY_MAX        0.95f
#define DUTY_MIN        0.05f
#define ADC_SAMPLES     8
#define OVP_THRESHOLD   420.0f
#define OCP_THRESHOLD   32.0f

typedef enum {
    ST_IDLE = 0,
    ST_PRECHARGE,
    ST_CHARGE_CC,
    ST_CHARGE_CV,
    ST_FAULT
} charge_state_t;

typedef struct {
    float vout;
    float iout;
    float vref;
    float duty;
    float integ;
    charge_state_t state;
    uint16_t fault_flags;
} obc_ctx_t;

/* ---- PI current regulator with anti-windup and duty clamping ---------- */
float pfc_current_loop(obc_ctx_t *ctx, float iref, float imeas)
{
    float err = iref - imeas;
    float kp = 0.0042f;
    float ki = 0.00011f;
    float duty;

    /* integrator with conditional anti-windup */
    ctx->integ += ki * err;
    if (ctx->integ > DUTY_MAX) {
        ctx->integ = DUTY_MAX;
    } else if (ctx->integ < DUTY_MIN) {
        ctx->integ = DUTY_MIN;
    }

    duty = kp * err + ctx->integ;

    /* soft-start ramp: limit slew during the first 50 ms */
    if (ctx->state == ST_PRECHARGE) {
        if (duty > ctx->duty + 0.002f) {
            duty = ctx->duty + 0.002f;
        }
    }

    if (duty > DUTY_MAX) {
        duty = DUTY_MAX;
    }
    if (duty < DUTY_MIN) {
        duty = DUTY_MIN;
    }

    ctx->duty = duty;
    return duty;
}

/* ---- averaged ADC sampling with outlier rejection -------------------- */
float sample_bus_voltage(volatile uint16_t *adc_reg)
{
    uint32_t acc = 0;
    uint16_t raw;
    int i;

    for (i = 0; i < ADC_SAMPLES; i++) {
        raw = *adc_reg;
        if (raw == 0u) {
            continue;              /* skip a dropped conversion */
        }
        acc += raw;
    }

    return (float)acc / (float)ADC_SAMPLES;
}

/* ---- protection ladder, classic goto cleanup ------------------------- */
int run_protection_check(obc_ctx_t *ctx)
{
    int status = 0;

    if (ctx->vout > OVP_THRESHOLD) {
        ctx->fault_flags |= 0x0001u;
        status = -1;
        goto shutdown;
    }

    if (ctx->iout > OCP_THRESHOLD) {
        ctx->fault_flags |= 0x0002u;
        status = -2;
        goto shutdown;
    }

    if (ctx->fault_flags != 0u) {
        status = -3;
        goto shutdown;
    }

    return status;

shutdown:
    ctx->duty = 0.0f;
    ctx->state = ST_FAULT;
    return status;
}

/* ---- charge state machine -------------------------------------------- */
void state_machine_step(obc_ctx_t *ctx)
{
    switch (ctx->state) {
    case ST_IDLE:
        if (ctx->vout > 40.0f) {
            ctx->state = ST_PRECHARGE;
        }
        break;

    case ST_PRECHARGE:
        if (ctx->vout > 380.0f) {
            ctx->state = ST_CHARGE_CC;
        } else if (ctx->vout < 30.0f) {
            ctx->state = ST_FAULT;
        }
        break;

    case ST_CHARGE_CC:
        if (ctx->vout >= ctx->vref) {
            ctx->state = ST_CHARGE_CV;
        }
        break;

    case ST_CHARGE_CV:
        if (ctx->iout < 0.5f) {
            ctx->state = ST_IDLE;
        }
        break;

    case ST_FAULT:
    default:
        ctx->duty = 0.0f;
        ctx->integ = 0.0f;
        break;
    }
}

/* ---- retry loop with do/while and early exit ------------------------- */
int wait_for_pfc_ready(volatile uint32_t *status_reg, int max_attempts)
{
    int attempts = 0;
    int ready = 0;

    do {
        attempts++;
        if ((*status_reg & 0x01u) != 0u) {
            ready = 1;
            break;
        }
    } while (attempts < max_attempts);

    return ready;
}

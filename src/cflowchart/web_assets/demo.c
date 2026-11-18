/* demo.c -- paste your own code over this; the diagram follows along.
 *
 * Deliberately exercises the constructs that break naive tools:
 * empty-case fallthrough, goto cleanup, do-while, continue.
 */

#define VOUT_MAX   32.0f
#define OCP_LIMIT  18.5f

typedef enum { ST_IDLE, ST_PRECHARGE, ST_RUN, ST_FAULT } state_t;

static state_t  g_state = ST_IDLE;
static float    g_duty  = 0.0f;
static uint16_t g_fault = 0;

void obc_step(float vref, float vfb, float iload)
{
    float err;
    float duty;

    switch (g_state) {
    case ST_IDLE:
    case ST_PRECHARGE:                 /* empty case falls through on purpose */
        if (vfb > 12.0f) {
            g_state = ST_RUN;
        }
        break;

    case ST_RUN:
        if (iload > OCP_LIMIT) {
            g_fault |= FAULT_OCP;
            goto shutdown;
        }
        err  = vref - vfb;
        duty = g_duty + 0.02f * err;
        if (duty > 0.95f) {
            duty = 0.95f;
        }
        g_duty = duty;
        break;

    case ST_FAULT:
    default:
        g_duty = 0.0f;
        break;
    }

    if (g_fault) {
        goto shutdown;
    }
    return;

shutdown:
    g_duty  = 0.0f;
    g_state = ST_FAULT;
}

int wait_for_pfc_ready(uint32_t timeout_ms)
{
    uint32_t elapsed = 0;

    do {
        if (pfc_status() == PFC_OK) {
            return 1;
        }
        if (g_fault) {
            break;
        }
        elapsed += 1;
    } while (elapsed < timeout_ms);

    return 0;
}

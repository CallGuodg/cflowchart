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

/* 接口演示：三种方向在同一个函数里都出现
 *   vbus  只读            -> 输入
 *   soc   先读后写        -> 读写
 *   fault 只写            -> 输出
 *   返回值                -> 输出
 */
int obc_status(float vbus, float *soc, uint16_t *fault)
{
    uint16_t flags = 0;

    if (vbus < 9.0f) {
        flags |= FAULT_UVLO;
    }
    if (vbus > VOUT_MAX) {
        flags |= FAULT_OV;
    }

    *soc = (*soc < 1.0f) ? *soc + 0.01f : 1.0f;
    *fault = flags;

    return flags == 0 ? 0 : -1;
}

/* 没有参数、没有返回值，接口全在文件级状态上——控制代码里最常见的一种。
 *   g_fault  只读  -> 输入
 *   g_duty   只写  -> 输出
 *   g_state  只写  -> 输出
 */
void obc_fault_task(void)
{
    if (g_fault != 0) {
        g_duty  = 0.0f;
        g_state = ST_FAULT;
    }
}


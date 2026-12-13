/* Innoshift K1 Link firmware - PTT, radio power switch, supply voltage, LEDs, button.  Copyright (c) 2026 Innoshift B.V., MIT License. */
#include "driver/gpio.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_adc/adc_cali.h"
#include "esp_adc/adc_cali_scheme.h"
#include "esp_log.h"
#include "k1link.h"

#define VSENSE_CHANNEL ADC_CHANNEL_9          /* GPIO10 */
#define VSENSE_RATIO   11.0f                  /* 100k / 10k divider */
static const char *TAG = "radio";
static adc_oneshot_unit_handle_t s_adc;
static adc_cali_handle_t s_cali;
static bool s_have_cali, s_ptt, s_power;

void radio_init(void)
{
    /* outputs low before they are enabled: transmitter off, radio supply off */
    gpio_set_level(PIN_PTT, 0);
    gpio_set_level(PIN_PWR_EN, 0);
    gpio_config_t out = { .pin_bit_mask = BIT64(PIN_PTT) | BIT64(PIN_PWR_EN) | BIT64(PIN_LED_STATUS) | BIT64(PIN_LED_TX), .mode = GPIO_MODE_OUTPUT };
    gpio_config(&out);
    gpio_set_level(PIN_PTT, 0);
    gpio_set_level(PIN_PWR_EN, 0);
    gpio_config_t in = { .pin_bit_mask = BIT64(PIN_AUX) | BIT64(PIN_BOOT), .mode = GPIO_MODE_INPUT, .pull_up_en = GPIO_PULLUP_ENABLE };
    gpio_config(&in);
    /* the serial transmit pin shares the PTT line of the radio: both serial pins stay inputs */
    gpio_config_t hz = { .pin_bit_mask = BIT64(PIN_RADIO_UTX) | BIT64(PIN_RADIO_URX), .mode = GPIO_MODE_INPUT };
    gpio_config(&hz);

    adc_oneshot_unit_init_cfg_t ucfg = { .unit_id = ADC_UNIT_1 };
    if (adc_oneshot_new_unit(&ucfg, &s_adc) != ESP_OK) { ESP_LOGE(TAG, "ADC init failed"); s_adc = NULL; return; }
    adc_oneshot_chan_cfg_t ccfg = { .atten = ADC_ATTEN_DB_6, .bitwidth = ADC_BITWIDTH_DEFAULT };
    adc_oneshot_config_channel(s_adc, VSENSE_CHANNEL, &ccfg);
    adc_cali_curve_fitting_config_t cal = { .unit_id = ADC_UNIT_1, .chan = VSENSE_CHANNEL, .atten = ADC_ATTEN_DB_6, .bitwidth = ADC_BITWIDTH_DEFAULT };
    s_have_cali = adc_cali_create_scheme_curve_fitting(&cal, &s_cali) == ESP_OK;
}

bool radio_ptt_get(void) { return s_ptt; }
void radio_ptt_set(bool on)
{
    s_ptt = on;
    gpio_set_level(PIN_PTT, on);
    gpio_set_level(PIN_LED_TX, on);
}

bool radio_power_get(void) { return s_power; }
void radio_power_set(bool on)
{
    if (!on) radio_ptt_set(false);
    s_power = on;
    gpio_set_level(PIN_PWR_EN, on);
}

float radio_supply_volts(void)
{
    int raw = 0, mv = 0;
    if (!s_adc || adc_oneshot_read(s_adc, VSENSE_CHANNEL, &raw) != ESP_OK) return 0;
    if (s_have_cali) adc_cali_raw_to_voltage(s_cali, raw, &mv); else mv = raw * 1750 / 4095;
    return mv * VSENSE_RATIO / 1000.0f;
}

bool radio_aux_active(void) { return gpio_get_level(PIN_AUX) == 0; }
void led_status(bool on) { gpio_set_level(PIN_LED_STATUS, on); }
bool boot_button_pressed(void) { return gpio_get_level(PIN_BOOT) == 0; }

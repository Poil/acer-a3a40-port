/*
 * NT71397 WUXGA DSI video-mode panel (NT65902 power IC) — Acer Iconia Tab 10 A3-A40.
 *
 * Reconstructed 2026-12-18 by disassembling the stock Acer kernel
 * (Linux 3.18.22, Acer_AV0M0_A3-A40_9.001.00_WW_GEN1, boot.bin):
 *   LCM_DRIVER struct at Image+0xd03460, name "NT71397_WUXGA_DSI_VDO_NT65902".
 * Not compiled or tested yet. Every value below comes from the stock binary;
 * the stock LCM_PARAMS is 0x3d8 bytes (douglas tree: 0x370), dsi.* fields
 * sit 0x60 later up to word_count..horizontal_active_pixel, and PLL_CLOCK at
 * 0x290 — the field mapping was anchored on 1920/1200/5760 and is consistent.
 *
 * Device tree (stock DTB):
 *   lcm { compatible = "mediatek,lcm";
 *         lcm_power_gpio = <&pio 84 0>;   // GPIO84, panel power enable
 *         lcm_reset_gpio = <&pio 30 0>;   // GPIO30, panel reset
 *         reg-lcm-supply = <&mt_pmic_vgp3_ldo_reg>; };  // VGP3 at 1.8 V
 * Backlight: TI LP8557 at I2C 0x2C (separate driver, lp855x).
 */
#include <linux/kernel.h>
#include <linux/string.h>
#include <linux/of.h>
#include <linux/of_gpio.h>
#include <linux/gpio.h>
#include <linux/platform_device.h>
#include <linux/regulator/consumer.h>
#include "lcm_drv.h"

#define FRAME_WIDTH  1920
#define FRAME_HEIGHT 1200

static LCM_UTIL_FUNCS lcm_util;
#define MDELAY(n) (lcm_util.mdelay(n))
#define dsi_set_cmdq(pdata, queue_size, force_update) \
	lcm_util.dsi_set_cmdq(pdata, queue_size, force_update)

static unsigned int GPIO_LCD_PWR_EN; /* stock: lcm_util+0xe0 */
static unsigned int GPIO_LCD_RST;    /* stock: lcm_util+0xe4 */
static struct regulator *lcm_vgp;    /* stock: lcm_util+0xe8 */

/* stock 0x423648 */
static void lcm_get_gpio(void)
{
	struct device_node *np = of_find_compatible_node(NULL, NULL, "mediatek,lcm");

	GPIO_LCD_PWR_EN = of_get_named_gpio(np, "lcm_power_gpio", 0);
	GPIO_LCD_RST = of_get_named_gpio(np, "lcm_reset_gpio", 0);
}

/* stock 0x423544: gpio_direction_output + gpio_set_value */
static void lcm_set_gpio_output(unsigned int gpio, unsigned int value)
{
	gpio_direction_output(gpio, value);
	gpio_set_value(gpio, value);
}

/* stock 0x42372c: VGP3 to exactly 1.8 V, then enable */
static int lcm_vgp_supply_enable(void)
{
	int ret;

	if (!lcm_vgp)
		return 0;
	ret = regulator_set_voltage(lcm_vgp, 1800000, 1800000);
	if (ret)
		return ret;
	ret = regulator_get_voltage(lcm_vgp);
	if (ret != 1800000)
		pr_err("LCM: check regulator voltage=1800000 fail! (voltage: %d)\n", ret);
	return regulator_enable(lcm_vgp);
}

/* stock 0x42392c */
static int lcm_vgp_supply_disable(void)
{
	if (lcm_vgp && regulator_is_enabled(lcm_vgp))
		return regulator_disable(lcm_vgp);
	return 0;
}

/* stock 0x4234dc ("init_lcm_registers"): only a DSI "Turn On Peripheral" */
static void init_lcm_registers(void)
{
	unsigned int data_array[1];

	MDELAY(10);
	MDELAY(80);
	data_array[0] = 0x00003200; /* DSI short packet, data type 0x32 */
	dsi_set_cmdq(data_array, 1, 1);
}

static void lcm_set_util_funcs(const LCM_UTIL_FUNCS *util)
{
	memcpy(&lcm_util, util, sizeof(LCM_UTIL_FUNCS));
}

/* stock 0x423580 */
static void lcm_get_params(LCM_PARAMS *params)
{
	memset(params, 0, sizeof(LCM_PARAMS));

	params->type = LCM_TYPE_DSI;
	params->width = FRAME_WIDTH;
	params->height = FRAME_HEIGHT;

	params->dsi.mode = SYNC_EVENT_VDO_MODE;
	params->dsi.LANE_NUM = LCM_FOUR_LANE;
	params->dsi.data_format.format = LCM_DSI_FORMAT_RGB888;
	params->dsi.packet_size = 256;
	params->dsi.PS = LCM_PACKED_PS_24BIT_RGB888;
	params->dsi.word_count = FRAME_WIDTH * 3;

	params->dsi.vertical_sync_active = 2;
	params->dsi.vertical_backporch = 15;
	params->dsi.vertical_frontporch = 60;
	params->dsi.vertical_active_line = FRAME_HEIGHT;

	params->dsi.horizontal_sync_active = 2;
	params->dsi.horizontal_backporch = 60;
	params->dsi.horizontal_frontporch = 80;
	params->dsi.horizontal_active_pixel = FRAME_WIDTH;

	/* (1920+2+60+80) x (1200+2+15+60) x 60 Hz ≈ 158 MHz pixel clock */
	params->dsi.PLL_CLOCK = 455;
	params->dsi.ssc_disable = 1;
	params->dsi.cont_clock = 1;
}

/* stock init (0x4238c4) and resume (0x4237f8) are identical */
static void lcm_init(void)
{
	lcm_get_gpio();
	lcm_set_gpio_output(GPIO_LCD_PWR_EN, 1);
	lcm_vgp_supply_enable();
	MDELAY(20);
	lcm_set_gpio_output(GPIO_LCD_RST, 1);
	MDELAY(20);
	MDELAY(200);
	init_lcm_registers();
}

/* stock 0x4239a8 */
static void lcm_suspend(void)
{
	lcm_get_gpio();
	lcm_set_gpio_output(GPIO_LCD_RST, 0);
	MDELAY(20);
	lcm_set_gpio_output(GPIO_LCD_PWR_EN, 0);
	lcm_vgp_supply_disable();
	MDELAY(20);
}

static void lcm_resume(void)
{
	lcm_init();
}

/*
 * The stock driver also gets the "reg-lcm" regulator in a platform driver
 * (not reconstructed here: standard MTK lcm_vgp probe, devm_regulator_get).
 * Stock suspend_power (0x423a00) and resume_power (0x423860) not decoded yet;
 * init_power (0x4234d8) is an empty function.
 */
LCM_DRIVER nt71397_wuxga_dsi_vdo_nt65902_lcm_drv = {
	.name = "NT71397_WUXGA_DSI_VDO_NT65902",
	.set_util_funcs = lcm_set_util_funcs,
	.get_params = lcm_get_params,
	.init = lcm_init,
	.suspend = lcm_suspend,
	.resume = lcm_resume,
};

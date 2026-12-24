import { expect, test, type Page } from '@playwright/test'

const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })

async function capture(page: Page, name: string) {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)
  expect(overflow, `${name} must not scroll sideways`).toBeLessThanOrEqual(0)
  await page.screenshot({ path: `test-results/${name}.png` })
}

async function addItem(page: Page, name: string, category: string, extra?: () => Promise<void>) {
  await button(page, 'Agregar').click()
  const dialog = page.getByRole('dialog')
  await dialog.getByLabel('¿Qué hace falta?').fill(name)
  await dialog.getByText(category, { exact: true }).click()
  await extra?.()
  await dialog.getByRole('button', { name: /^Agregar( igual)?$/ }).click()
  await expect(dialog).toBeHidden()
}

test('a family sets up the app and shops together', async ({ browser }) => {
  const errors: string[] = []
  const newPhone = async () => {
    const page = await (await browser.newContext()).newPage()
    page.on('pageerror', (error) => errors.push(String(error)))
    await page.goto('/')
    return page
  }

  // Ana creates the family
  const ana = await newPhone()
  for (const name of ['Ana', 'Beto']) {
    await ana.getByLabel('Nombre').fill(name)
    await ana.keyboard.press('Enter')
  }
  await button(ana, 'Continuar').click()
  await ana.getByText('Ana', { exact: true }).click()
  await button(ana, 'Continuar').click()
  await ana.getByLabel('Crea tu contraseña').fill('clave-ana')
  await button(ana, 'Terminar').click()
  await expect(ana.getByText('Todo comprado')).toBeVisible()
  await capture(ana, 'empty')

  // Beto signs in for the first time
  const beto = await newPhone()
  await beto.getByRole('button', { name: 'Beto' }).click()
  await beto.getByLabel('Crea tu contraseña').fill('clave-beto')
  await button(beto, 'Crear y entrar').click()
  await expect(beto.getByText('Todo comprado')).toBeVisible()

  // Ana adds products and Beto sees them without reloading
  await button(ana, 'Agregar').click()
  await ana.getByRole('dialog').getByRole('button', { name: 'Agregar', exact: true }).click()
  await expect(ana.getByRole('alert')).toHaveText('Escribe qué hace falta.')
  await button(ana, 'Cerrar').click()
  await addItem(ana, 'Leche', 'Bebidas', async () => {
    await button(ana, 'Más').click()
    await ana.getByLabel('Unidad').selectOption('L')
    await ana.getByLabel('Detalles').fill('Descremada, sin lactosa')
    const png = await ana.screenshot()
    await ana.getByLabel('Elegir foto').setInputFiles({ name: 'leche.png', mimeType: 'image/png', buffer: png })
    await expect(ana.getByAltText('Foto elegida')).toBeVisible()
    await capture(ana, 'form')
  })
  await addItem(ana, 'Detergente', 'Limpieza')
  await addItem(ana, 'Tomates', 'Alimentos', async () => {
    await ana.getByLabel('Cantidad').fill('1,5')
    await ana.getByLabel('Unidad').selectOption('kg')
  })
  await addItem(ana, 'Alimento para gato con un nombre bastante largo', 'Mascotas')
  await expect(beto.getByText('Faltan 4 productos')).toBeVisible({ timeout: 2_000 })
  await expect(beto.getByText('1,5 kg')).toBeVisible()

  // Beto is warned about a duplicate, edits, filters and buys
  await button(beto, 'Agregar').click()
  await beto.getByLabel('¿Qué hace falta?').fill('leche')
  await expect(beto.getByText('Ya está en la lista: 2 L, lo pidió Ana.')).toBeVisible()
  await button(beto, 'Cerrar').click()
  await beto.getByRole('button', { name: /^Leche/ }).click()
  await beto.getByLabel('¿Qué hace falta?').fill('Leche entera')
  await button(beto, 'Guardar').click()
  await expect(beto.getByText('Leche entera')).toBeVisible()

  // Beto is not an admin: he cannot buy, nor delete what Ana asked for
  await expect(beto.getByRole('button', { name: /como comprado$/ })).toHaveCount(0)
  await beto.getByRole('button', { name: /^Tomates/ }).click()
  await expect(button(beto, 'Guardar')).toBeVisible()
  await expect(button(beto, 'Eliminar')).toHaveCount(0)
  await button(beto, 'Cerrar').click()

  // ...but he can delete his own request, and undo it
  await addItem(beto, 'Pan', 'Alimentos')
  await beto.getByRole('button', { name: /^Pan/ }).click()
  await button(beto, 'Eliminar').click()
  await expect(beto.getByText('Faltan 4 productos')).toBeVisible()
  await button(beto, 'Deshacer').click()
  await expect(beto.getByText('Faltan 5 productos')).toBeVisible()
  await capture(beto, 'list-member')

  // Ana, the admin, filters, buys and undoes
  await button(ana, 'Limpieza').click()
  await expect(ana.getByText('Leche entera')).toBeHidden()
  await button(ana, 'Marcar Detergente como comprado').click()
  await expect(ana.getByText('Lo compró Ana')).toBeVisible()
  await button(ana, 'Todo').click()
  await capture(ana, 'list-admin')
  await expect(beto.getByText('Lo compró Ana')).toBeVisible({ timeout: 2_000 })
  await button(ana, 'Deshacer').click()
  await expect(ana.getByText('Faltan 5 productos')).toBeVisible()

  // Beto opens the photo to know which milk it is
  await button(beto, 'Ver foto de Leche entera').click()
  const photo = beto.getByAltText('Foto de Leche entera')
  await expect(photo).toBeVisible()
  expect(await photo.evaluate((img: HTMLImageElement) => img.decode().then(() => img.naturalWidth))).toBeGreaterThan(100)
  await capture(beto, 'photo')
  await button(beto, 'Cerrar foto').click()

  // Once bought, Beto asks for the milk again from the history, photo included
  await button(ana, 'Marcar Leche entera como comprado').click()
  await beto.getByRole('link', { name: 'Historial' }).click()
  await expect(beto.getByRole('heading', { name: 'Hoy' })).toBeVisible()
  await beto.getByLabel('Buscar en el historial').fill('LÉCHE')
  await button(beto, 'Pedir Leche entera otra vez').click()
  await expect(beto.getByText('Leche entera: en la lista')).toBeVisible()
  await expect(beto.getByText('En la lista', { exact: true })).toBeVisible()
  await capture(beto, 'history')
  await expect(button(ana, 'Marcar Leche entera como comprado')).toBeVisible({ timeout: 2_000 })
  await expect(ana.getByText('Lo pidió Beto')).toHaveCount(2)

  // Undo, then ask again changing the quantity
  await button(beto, 'Deshacer').click()
  await beto.getByRole('button', { name: /^Leche entera/ }).click()
  await button(beto, 'Más').click()
  await beto.getByRole('dialog').getByRole('button', { name: 'Agregar', exact: true }).click()
  await expect(ana.getByText('3 L')).toBeVisible({ timeout: 2_000 })
  await expect(ana.getByRole('button', { name: 'Ver foto de Leche entera' })).toHaveCount(2)

  // Resetting Beto's password signs his phone out
  await ana.getByRole('link', { name: 'Perfil' }).click()
  await ana.getByRole('button', { name: 'Beto' }).click()
  await button(ana, 'Restablecer contraseña').click()
  await button(ana, 'Toca otra vez para confirmar').click()
  await expect(beto.getByText('¿Quién eres?')).toBeVisible({ timeout: 2_000 })

  expect(errors).toEqual([])
})

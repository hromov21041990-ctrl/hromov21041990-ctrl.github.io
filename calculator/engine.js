/* PelletsGrupp preliminary space-heating estimator. No network or personal data. */
(function (root) {
  'use strict';
  const climates = {
    ekaterinburg: { name: 'Екатеринбург', design: -30, average: -5.1, days: 216 },
    chelyabinsk: { name: 'Челябинск', design: -31, average: -6.2, days: 209 },
    tyumen: { name: 'Тюмень', design: -33, average: -6.4, days: 218 },
    perm: { name: 'Пермь', design: -32, average: -5, days: 221 },
    ufa: { name: 'Уфа', design: -31, average: -5.4, days: 206 }
  };
  const insulation = { good: 0.4, standard: 0.55, weak: 0.72 };
  const PELLET_KG_PER_KW_DAY = 2;
  const referenceClimate = { indoor: 22, outdoor: -30 };
  const defaults = {
    city: 'ekaterinburg', area: 160, height: 2.8, insulation: 'standard',
    indoor: 22, design: -30, average: -5.1, days: 216, reserve: 15,
    pelletPrice: 12500, calorific: 4.8, efficiency: 85,
    electricity: 7, dieselPrice: 82, gasPrice: 7, dieselEfficiency: 90,
    gasEfficiency: 92, knownLoss: false, loss: 12
  };
  const limits = {
    area: [10, 10000], height: [2, 12], indoor: [10, 28], design: [-65, 5],
    average: [-35, 10], days: [30, 365], reserve: [0, 30],
    pelletPrice: [1000, 100000], calorific: [3, 6], efficiency: [50, 98],
    electricity: [0.1, 50], dieselPrice: [1, 300], gasPrice: [0.1, 100],
    dieselEfficiency: [50, 98], gasEfficiency: [50, 100], loss: [0.5, 2000]
  };
  const names = {
    area: 'Отапливаемая площадь', height: 'Высота потолков', indoor: 'Температура в доме',
    design: 'Расчётная температура зимой', average: 'Средняя температура сезона',
    days: 'Продолжительность сезона', reserve: 'Запас мощности', pelletPrice: 'Цена пеллет',
    calorific: 'Теплотворность пеллет', efficiency: 'Сезонный КПД',
    electricity: 'Цена электроэнергии', dieselPrice: 'Цена дизеля', gasPrice: 'Цена газа',
    dieselEfficiency: 'КПД дизельного котла', gasEfficiency: 'КПД газового котла', loss: 'Известные теплопотери'
  };
  function validate(input) {
    const errors = {};
    for (const [key, [min, max]] of Object.entries(limits)) {
      if ((key === 'loss' && !input.knownLoss) || (['area', 'height'].includes(key) && input.knownLoss)) continue;
      const value = input[key];
      if (typeof value !== 'number' || !Number.isFinite(value) || value < min || value > max) {
        errors[key] = `${names[key]}: допустимо от ${min} до ${max}.`;
      }
    }
    if (!input.knownLoss && !(input.insulation in insulation)) errors.insulation = 'Выберите утепление здания.';
    if (!errors.design && !errors.average && !errors.indoor && !(input.design < input.average && input.average < input.indoor)) {
      errors.average = 'Средняя температура сезона должна быть выше расчётного мороза и ниже температуры в доме.';
    }
    if (!errors.days && !Number.isInteger(input.days)) errors.days = 'Укажите целое число дней.';
    return errors;
  }
  function calculate(input) {
    const errors = validate(input);
    if (Object.keys(errors).length) return { ok: false, errors };
    const delta = input.indoor - input.design;
    // H is the whole-building heat-loss coefficient (W/K). q is an approximate proxy,
    // including ordinary ventilation losses; do not add a second ventilation allowance.
    const heatCoefficient = input.knownLoss ? input.loss * 1000 / delta : input.area * input.height * insulation[input.insulation];
    const peak = heatCoefficient * delta / 1000;
    const degreeDays = (input.indoor - input.average) * input.days;
    // Owner's empirical maximum is 2 kg/(kW·day) at +22/-30 °C.
    // Normalize the building to that reference, then scale by temperature difference.
    // Boiler sizing reserve never enters the consumption estimate.
    const referenceDelta = referenceClimate.indoor - referenceClimate.outdoor;
    const referencePeak = heatCoefficient * referenceDelta / 1000;
    const referenceDayKg = referencePeak * PELLET_KG_PER_KW_DAY;
    const coldDayKg = referenceDayKg * delta / referenceDelta;
    const seasonLoadFactor = (input.indoor - input.average) / delta;
    const averageDayKg = coldDayKg * seasonLoadFactor;
    const massKg = averageDayKg * input.days;
    const usefulPelletEnergy = input.calorific * input.efficiency / 100;
    // Compare fuels against the same useful-heat equivalent of this pellet quantity.
    // This is not an independent degree-day prediction of seasonal heat demand.
    const energy = massKg * usefulPelletEnergy;
    const pricePerHeat = {
      pellets: input.pelletPrice / 1000 / usefulPelletEnergy,
      electricity: input.electricity,
      diesel: input.dieselPrice / (10 * input.dieselEfficiency / 100),
      gas: input.gasPrice / (9.5 * input.gasEfficiency / 100)
    };
    const costs = Object.fromEntries(Object.entries(pricePerHeat).map(([key, value]) => [key, value * energy]));
    return {
      ok: true, peak, capacity: peak * (1 + input.reserve / 100), heatCoefficient, degreeDays, energy,
      massKg, tonnes: massKg / 1000, averageDayKg, pelletKgPerKwDay: PELLET_KG_PER_KW_DAY,
      coldDayKg, seasonLoadFactor, referencePeak, referenceDayKg, cost: costs.pellets, costs, pricePerHeat,
      averagePower: energy / (input.days * 24)
    };
  }
  function recommend(capacity, models) {
    if (!Number.isFinite(capacity) || capacity <= 0) return null;
    return models.filter(x => x.max >= capacity).sort((a, b) => a.max - b.max)[0] || null;
  }
  const api = { PELLET_KG_PER_KW_DAY, referenceClimate, climates, insulation, defaults, limits, names, validate, calculate, recommend };
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.PelletCalculator = api;
})(typeof window === 'object' ? window : globalThis);

import axios from 'axios';

const api = axios.create({ baseURL: '/api' });

// ── Trains ──────────────────────────────────────────────────────────────────
export const getTrains = () => api.get('/trains/');
export const getTrain = (id: string) => api.get(`/trains/${id}`);

// ── Optimise (Layer 1) ──────────────────────────────────────────────────────
export const runOptimization = (crewCount = 3) =>
  api.post('/optimize/run', { crew_count: crewCount });
export const getOptimizationResults = () => api.get('/optimize/results');
export const getReadiness = (id: string) => api.get(`/optimize/readiness/${id}`);

// ── Schedule (Layer 2) ──────────────────────────────────────────────────────
export const runSchedule = (serviceDate?: string) =>
  api.post('/schedule/run', serviceDate ? { service_date: serviceDate } : {});
export const getScheduleResults = () => api.get('/schedule/results');
export const getTimetable = (date?: string) =>
  api.get('/schedule/timetable', { params: date ? { date } : {} });

// ── What-If ─────────────────────────────────────────────────────────────────
export const getStandbyTrains = () => api.get('/whatif/standby-trains');
export const getSwapScenarios = () => api.get('/whatif/scenarios');
export const analyzeSwap = (scheduledId: string, standbyId: string) =>
  api.post('/whatif/analyze', {
    scheduled_train_id: scheduledId,
    standby_train_id: standbyId,
  });

// ── Onboarding ──────────────────────────────────────────────────────────────
export const seedData = () => api.post('/onboarding/seed');
export const getDepots = () => api.get('/onboarding/depot');
export const addDepot = (depot: any) => api.post('/onboarding/depot', depot);
export const uploadFiles = (formData: FormData) =>
  api.post('/onboarding/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });

// ── Nightly ─────────────────────────────────────────────────────────────────
export const getTrainIds = () => api.get('/nightly/trains');
export const getTrainFitness = (id: string) => api.get(`/nightly/train/${id}/fitness`);
export const getInvalidCerts = (dept: string) =>
  api.get(`/nightly/department/${dept}/invalid-certificates`);
export const updateTrain = (data: any) => api.post('/nightly/update/train', data);
export const getParkingBays = () => api.get('/nightly/parking/bays');
export const getParkingAssignments = () => api.get('/nightly/parking/assignments');
export const createParking = (data: any) => api.post('/nightly/parking/assignment', data);
export const releaseParking = (trainId: string) =>
  api.delete(`/nightly/parking/release/${trainId}`);

// ── Operators ───────────────────────────────────────────────────────────────
export const getOperators = () => api.get('/operators/');
export const getOperatorDuty = (id: string) => api.get(`/operators/${id}/duty`);
export const getAllDuties = () => api.get('/operators/duties');
export const markLeave = (operatorId: string) =>
  api.post('/operators/leave', { operator_id: operatorId });

// ── Predictions ─────────────────────────────────────────────────────────────
export const getRotationSchedule = () => api.get('/predictions/rotation');
export const getDelayPredictions = () => api.get('/predictions/delays');

export default api;

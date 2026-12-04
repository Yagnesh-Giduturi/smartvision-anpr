import {render,screen} from '@testing-library/react';
import {beforeEach,describe,expect,it,vi} from 'vitest';
import App from './App';

vi.mock('../services/api',()=>({
  API_BASE:'http://127.0.0.1:8000',
  wsUrl:()=> 'ws://127.0.0.1:8000/ws/detections',
  request:vi.fn(async(path:string)=>{
    if(path==='/api/status')return {vehicle_model_ready:false,plate_model_ready:false,plate_model_configured:false,ocr_ready:false,processing_fps:0};
    if(path==='/api/config')return {vehicle_confidence:.35,plate_confidence:.35,ocr_confidence:.45,process_every_n_frames:2,ocr_every_n_frames:8};
    if(path==='/api/history')return {vehicles:[]};
    return {};
  })
}));

describe('SmartVision dashboard',()=>{
  beforeEach(()=>{
    Object.defineProperty(navigator,'mediaDevices',{configurable:true,value:{enumerateDevices:async()=>[]}});
  });
  it('renders camera, live statistics, threshold controls, and session history',async()=>{
    render(<App/>);
    expect(await screen.findByRole('heading',{name:'Vehicle monitoring'})).toBeInTheDocument();
    expect(screen.getByRole('heading',{name:'Camera feed'})).toBeInTheDocument();
    expect(screen.getByText('Processing FPS')).toBeInTheDocument();
    expect(screen.getByRole('button',{name:'Apply thresholds'})).toBeInTheDocument();
    expect(screen.getByText(/No vehicles recorded yet/)).toBeInTheDocument();
    expect(screen.getByRole('button',{name:'Start camera'})).toBeEnabled();
    expect(screen.getByText(/press Start camera to request browser access/)).toBeInTheDocument();
  });
});

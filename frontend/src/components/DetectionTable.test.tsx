import {fireEvent,render,screen} from '@testing-library/react';
import {describe,expect,it,vi} from 'vitest';
import DetectionTable from './DetectionTable';

const record={session_id:'session',track_id:12,vehicle_type:'car',vehicle_confidence:.94,plate_confidence:.88,ocr_confidence:.91,plate_text:'TS09AB1234',status:'recognized',first_seen:'2026-11-11T10:00:00Z'};

describe('DetectionTable',()=>{
  it('renders tracked plate values and confidence fields',()=>{
    render(<DetectionTable rows={[record]} onSelect={vi.fn()}/>);
    expect(screen.getByText('TS09AB1234')).toBeInTheDocument();
    expect(screen.getByText('Recognized')).toBeInTheDocument();
    expect(screen.getByText('94%')).toBeInTheDocument();
  });
  it('opens the selected vehicle details when a record is clicked',()=>{
    const onSelect=vi.fn(); render(<DetectionTable rows={[record]} onSelect={onSelect}/>);
    fireEvent.click(screen.getByText('TS09AB1234').closest('tr'));
    expect(onSelect).toHaveBeenCalledWith(record);
  });
  it('shows the empty-session message when there are no detections',()=>{
    render(<DetectionTable rows={[]} onSelect={vi.fn()}/>);
    expect(screen.getByText(/No vehicles recorded yet/)).toBeInTheDocument();
  });
});

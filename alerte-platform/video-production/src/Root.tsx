import {Composition} from 'remotion';
import {CameroonPreview} from './CameroonPreview';
import {PresentationFilm} from './PresentationFilm';

export const Root = () => {
  return (
    <>
      <Composition
        id="CameroonPreview"
        component={CameroonPreview}
        durationInFrames={900}
        fps={30}
        width={1920}
        height={1080}
      />
      <Composition
        id="CameroonFlood"
        component={PresentationFilm}
        durationInFrames={9000}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={{title:'CAMEROON FLOOD CRISIS',accent:'#52D6C7',folder:'cameroon-flood',kind:'cameroon'}}
      />
      <Composition
        id="BlackoutUAE"
        component={PresentationFilm}
        durationInFrames={9000}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={{title:'BLACKOUT UAE',accent:'#83CBE4',folder:'blackout-uae',kind:'uae'}}
      />
    </>
  );
};

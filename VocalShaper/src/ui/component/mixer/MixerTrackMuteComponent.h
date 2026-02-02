#pragma once

#include <JuceHeader.h>

class MixerTrackMuteComponent final
	: public juce::Component,
	public juce::SettableTooltipClient {
public:
	MixerTrackMuteComponent();

	void paint(juce::Graphics& g) override;

	void mouseUp(const juce::MouseEvent& event) override;

	void updateIndex(int type, int index);
	void update();

private:
	int type = - 1, index = -1;
	bool mute = false;

	void changeMute();

	JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(MixerTrackMuteComponent)
};

    // Isolated input replay. The packaged game handles aim, arrows, damage and loot.
    if(FParse::Param(FCommandLine::Get(),TEXT("BowCamera"))){
        const int32 F=++DuelFrame;
        int32 Kind=0;
        FParse::Value(FCommandLine::Get(),TEXT("DuelForm="),Kind);
        int32 Tier=0;
        FParse::Value(FCommandLine::Get(),TEXT("BowTier="),Tier);
        const int32 Take=Tier; Tier=0;
        auto Press=[&](FKey Button,bool Down){
            PC->InputKey(FInputKeyEventArgs(nullptr,INPUTDEVICEID_NONE,Button,Down?IE_Pressed:IE_Released,Down?1.f:0.f,false,0));
        };
        auto ClickKey=[&](FKey Button){Press(Button,true);Press(Button,false);};
        if(F==8) ClickKey(EKeys::Enter);
        if(F==31){
            // Free one slot in the isolated arena arsenal for the actual workshop product.
            for(int32 I=0;I<SurvivalInventory::Slots;++I){
                if(Inventory->GetSlot(I).Type==SurvivalInventory::Item::WoodenClub){Inventory->RemoveItem(I,1);break;}
            }
            DzLoot::Bag Bag;
            const int32 Region=DzHabitat::Order[Tier];
            for(int& Qty:Bag.stock[Region])Qty=8;
            auto Result=DzExpedition::make(Bag,Region,6,[this](SurvivalInventory::Item Product){
                return Inventory->AddItem(static_cast<ESurvivalItem>(Product),1)==1;
            });
            if(Result!=DzExpedition::Result::Done){FPlatformMisc::RequestExit(false);return;}
            for(int32 I=0;I<SurvivalInventory::Slots;++I)
                if(Inventory->GetSlot(I).Type==SurvivalInventory::BowAt(Tier))Inventory->EquipTo(I,11);
        }
        if(F==35) ClickKey(EKeys::Eight);
        if(F>=36 && F<36+Kind) ClickKey(EKeys::Y);
        if(F==40 && CombatWeapon()!=SurvivalInventory::BowAt(Tier)){
            UE_LOG(LogTemp,Error,TEXT("Archery equip failed"));
            FPlatformMisc::RequestExit(false);return;
        }
        if(F==45)ClickKey(EKeys::L);
        if(DuelTarget.IsValid() && !KillFrame){
            auto* Beast=DuelTarget.Get();
            const auto Centre=Beast->GetActorLocation();
            const auto From=FollowCamera->GetComponentLocation();
            const auto Across=Beast->GetActorRightVector();
            const int32 Cycle=F<155?0:F<282?1:2;
            const bool Skull=Take==8 || (Take==1 && Cycle==0) || (Take!=1 && Cycle==2);
            const bool Leg=!Skull && (Cycle==0 || (Take==1 && Cycle==1));
            const double Sign=Take==2?-1.:1.;
            const double BaseZ=Skull?(Kind==1?56.:79.):Leg?(Kind==1?-43.:-57.):12.;
            const double BaseY=Leg?Sign*21.:0.;
            static double Z,Y;
            if(F==46 || F==155 || F==282 || F%10==0 || F==133 || F==249 || F==365){
                Z=BaseZ;Y=BaseY;
                bool FoundSpot=false;
                if(Leg || Skull){
                    for(int32 H:{0,9,-9,18,-18,27,-27,36,-36}){
                        for(int32 S:{0,9,-9,17,-17}){
                            const auto Test=Centre+Across*(BaseY+S)+FVector(0,0,BaseZ+H);
                            const auto Ray=(Test-From).GetSafeNormal();
                            const auto Probe=Beast->LocateArrow(Test-Ray*52.,Ray);
                            const auto Area=Probe.Zone;
                            if(Skull?Area==DzWound::Zone::Head:(Area==DzWound::Zone::LeftLeg || Area==DzWound::Zone::RightLeg)){
                                Z=BaseZ+H;Y=BaseY+S;FoundSpot=true;break;
                            }
                        }
                        if(FoundSpot)break;
                    }
                }
            }
            const double Air=(Centre-From).Size()/(Tier==9?6200.:4400.);
            const auto Aim=Centre+Across*Y+FVector(0,0,Z+490.*Air*Air)-From;
            PC->SetControlRotation(Aim.Rotation());
            if(F>=55 && (F-55)%116==0)Press(EKeys::LeftMouseButton,true);
            if(F>=135 && (F-135)%116==0)Press(EKeys::LeftMouseButton,false);
            if(F==129 || (Take==8 && F==106)){
                if(!TourEye.IsValid())TourEye=GetWorld()->SpawnActor<ACameraActor>();
                if(TourEye.IsValid()){
                    TourEye->GetCameraComponent()->SetFieldOfView(51.f);
                    PC->SetViewTarget(TourEye.Get());
                }
            }
            if(TourEye.IsValid()){
                const auto Front=Beast->GetActorForwardVector();
                const auto FocusPoint=Centre+FVector(0,0,Take==8?78.:Take==1?70.:0.);
                const double Reach=Take==8?246.:Take==1?301.:Kind==1?436.:536.;
                const double Arc=.84+.16*FMath::Sin((F-133)*.016);
                const auto Eye=FocusPoint+(Front*FMath::Cos(Arc)+Across*(Sign*FMath::Sin(Arc)))*Reach+FVector(0,0,12.);
                TourEye->SetActorLocationAndRotation(Eye,(FocusPoint-Eye).Rotation());
            }
            if(F%30==0)UE_LOG(LogTemp,Display,TEXT("Archer check f=%d pinned=%d pace=%.2f speed=%.1f"),F,Beast->ArrowCount(),Beast->Wounds.pace(),Beast->GetVelocity().Size2D());
        }
        if(KillFrame && TourEye.IsValid() && !ArrowBodies.IsEmpty() && ArrowBodies.Last().IsValid()){
            auto* Fallen=ArrowBodies.Last().Get();
            const auto Place=Fallen->PhysicalHip();
            const auto Gap=Place-GetActorLocation();
            const auto Heading=Gap.GetSafeNormal2D();
            const int32 Age=F-KillFrame;
            static int32 Arrived=0;
            if(Age>32 && Gap.Size2D()>124. && !Arrived)AddMovementInput(Heading,.94f);
            if(Age>54 && NearbyArrowBody() && Gap.Size2D()<160. && !Arrived)Arrived=F;
            if(Age>195 && NearbyArrowBody() && !Arrived)Arrived=F;
            if(Arrived && F==Arrived+72){
                UE_LOG(LogTemp,Display,TEXT("Archer check PICK f=%d pinned=%d ammo=%d"),F,Fallen->ArrowCount(),Inventory->CountItem(ESurvivalItem::Branch));
                ClickKey(EKeys::E);
            }
            if(Arrived && F==Arrived+80){
                UE_LOG(LogTemp,Display,TEXT("Archer check RESULT f=%d pinned=%d ammo=%d %s"),F,Fallen->ArrowCount(),Inventory->CountItem(ESurvivalItem::Branch),*Inventory->GetNotice());
            }
            if(F%60==0)UE_LOG(LogTemp,Display,TEXT("Archer check approach f=%d gap=%.0f ready=%d pinned=%d"),F,Gap.Size2D(),Arrived,Fallen->ArrowCount());
            const auto SideAxis=FVector::CrossProduct(FVector::UpVector,Heading);
            const auto LookAt=Place+FVector(0,0,10)+Heading*18.;
            const auto Desired=LookAt+SideAxis*(Take==3?-295.:295.)-Heading*130.+FVector(0,0,208);
            const auto Eye=FMath::VInterpTo(TourEye->GetActorLocation(),Desired,GetWorld()->GetDeltaSeconds(),3.6f);
            TourEye->SetActorLocationAndRotation(Eye,FMath::RInterpTo(TourEye->GetActorRotation(),(LookAt-Eye).Rotation(),GetWorld()->GetDeltaSeconds(),6.f));
        }
        if(F>=42 && F<=759 && F%3==0){
            const auto Path=FPaths::ProjectSavedDir()/FString::Printf(TEXT("Archery-%d-%04d.png"),Take,F);
            FScreenshotRequest::RequestScreenshot(Path,false,false);
        }
        if(F==780)FPlatformMisc::RequestExit(false);
        return;
    }
